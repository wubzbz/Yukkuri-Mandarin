"""拼音数据仓储：唯一直接执行 SQL 的模块。

仓储只负责数据存取，不打印、不读文件、不做参数提示；
缺项、失败等情况通过返回值或异常交给调用方处理。
"""

from __future__ import annotations

import functools
import os
import sqlite3
from pathlib import Path
from typing import Iterable, Iterator, List, Optional, Sequence, Union

from .connection import is_bundled_path, open_connection
from .errors import DatabaseUnavailableError, ReadOnlyDatabaseError
from .models import PinyinEntry
from ..mora import split_morae

#: SQLite 的变量上限约为 999，每行占 2 个参数
_CHUNK_SIZE = 400


def _translate_db_errors(method):
    """把 sqlite3 原生异常包装成 DatabaseUnavailableError。"""

    @functools.wraps(method)
    def wrapper(*args, **kwargs):
        try:
            return method(*args, **kwargs)
        except sqlite3.Error as exc:
            raise DatabaseUnavailableError(f"数据库操作失败：{exc}") from exc

    return wrapper


_SELECT_ALL = "SELECT yinjie, onset, rhyme, short FROM pinyin_data"

_UPSERT_SQL = (
    "INSERT INTO pinyin_data (yinjie, onset, rhyme, short) VALUES (?, ?, ?, ?) "
    "ON CONFLICT(yinjie) DO UPDATE SET "
    "onset = excluded.onset, rhyme = excluded.rhyme, short = excluded.short"
)


class PinyinRepository:
    """拼音数据仓储。

    仓储持有一个连接，既能查询也能写入；它本身是上下文管理器：

        with PinyinRepository.open() as repo:
            entry = repo.get("ni")
    """

    def __init__(self, conn: sqlite3.Connection, *, readonly: bool = False) -> None:
        """在已打开的连接上构造仓储。

        Args:
            conn: 由 :func:`yukkurimandarin.db.connection.connect` 打开、
                且已完成版本检查或建表的连接。
            readonly: 连接是否为只读；只读仓储拒绝写入。
        """
        self._conn = conn
        self._readonly = readonly

    @classmethod
    @_translate_db_errors
    def open(
        cls,
        path: Optional[Union[str, Path]] = None,
        *,
        readonly: bool = False,
        create: bool = False,
    ) -> "PinyinRepository":
        """打开数据库并返回仓储。

        Args:
            path: 数据库路径；None 表示随包分发的内置库（强制只读）。
            readonly: 是否只读打开。
            create: 文件不存在时是否允许新建。

        Returns:
            仓储对象；应配合 ``with`` 使用，以保证连接被关闭。
        """
        if readonly or path is None:
            readonly = True
        elif is_bundled_path(path):
            readonly = True
        return cls(
            open_connection(path, readonly=readonly, create=create),
            readonly=readonly,
        )

    @classmethod
    @_translate_db_errors
    def create(
        cls,
        path: Union[str, Path],
        entries: Iterable[PinyinEntry],
        *,
        overwrite: bool = False,
    ) -> None:
        """新建数据库文件并写入全部记录。

        先写同目录下的临时文件，全部成功后再原子替换目标文件；
        失败时目标文件保持不变。

        Args:
            path: 目标路径。
            entries: 全部记录。
            overwrite: 目标已存在时是否覆盖。

        Raises:
            FileExistsError: 目标已存在且 overwrite 为 False。
            ReadOnlyDatabaseError: 目标是随包分发的内置数据库。
            ValueError: entries 中有不合法的记录。
        """
        target = Path(path)
        if is_bundled_path(target):
            raise ReadOnlyDatabaseError(
                "内置数据库是只读资源，不能覆盖；请指定其他路径。"
            )
        if target.exists() and not overwrite:
            raise FileExistsError(f"数据库已存在：{target}")

        # 先物化并校验，任何一条非法都在创建临时文件之前失败
        validated = _prepare_entries(entries)
        temp = target.with_name(f".{target.name}.{os.getpid()}.tmp")
        _discard_temp(temp)
        try:
            _write_temp(temp, validated)
            os.replace(temp, target)
            # 旧库若残留 -wal/-shm/-journal，替换主文件后会被重放，必须清掉
            _remove_sidecars(target)
        except Exception:
            _discard_temp(temp)
            raise

    def close(self) -> None:
        """关闭底层连接。"""
        self._conn.close()

    def _ensure_writable(self) -> None:
        """只读仓储拒绝写入。"""
        if self._readonly:
            raise ReadOnlyDatabaseError("数据库以只读方式打开，不能写入。")

    def __enter__(self) -> "PinyinRepository":
        return self

    def __exit__(self, exc_type: object, exc_value: object, traceback: object) -> None:
        self.close()

    @_translate_db_errors
    def get(self, yinjie: str) -> Optional[PinyinEntry]:
        """精确查询一个音节。

        Returns:
            命中的记录；不存在时为 None。
        """
        row = self._conn.execute(
            f"{_SELECT_ALL} WHERE yinjie = ?", (yinjie,)
        ).fetchone()
        return None if row is None else _row_to_entry(row)

    @_translate_db_errors
    def get_many(self, yinjies: Sequence[str]) -> List[Optional[PinyinEntry]]:
        """批量精确查询。

        Args:
            yinjies: 音节序列，可重复。

        Returns:
            与输入等长、顺序一致的列表；未命中的位置为 None。

        Raises:
            TypeError: 传入的是单个字符串而不是序列。
        """
        if isinstance(yinjies, str):
            raise TypeError("yinjies 必须是音节序列，不能传单个字符串。")
        if not yinjies:
            return []
        result: List[Optional[PinyinEntry]] = []
        for chunk in _chunks(list(yinjies), _CHUNK_SIZE):
            result.extend(self._get_chunk(chunk))
        return result

    def _get_chunk(self, chunk: List[str]) -> List[Optional[PinyinEntry]]:
        """查询一个分块，返回与 chunk 等长的结果。"""
        placeholders = ",".join("(?,?)" for _ in chunk)
        params: List[object] = []
        for offset, yinjie in enumerate(chunk):
            params.extend([offset, yinjie])
        sql = (
            f"WITH input(ord, yinjie) AS (VALUES {placeholders}) "
            "SELECT input.ord AS ord, p.yinjie AS yinjie, p.onset AS onset, "
            "p.rhyme AS rhyme, p.short AS short "
            "FROM input LEFT JOIN pinyin_data AS p ON p.yinjie = input.yinjie "
            "ORDER BY input.ord"
        )
        chunk_result: List[Optional[PinyinEntry]] = [None] * len(chunk)
        for row in self._conn.execute(sql, params):
            if row["onset"] is not None:
                chunk_result[row["ord"]] = _row_to_entry(row)
        return chunk_result

    def iter_all(self) -> Iterator[PinyinEntry]:
        """流式遍历全部记录，按音节排序。"""
        try:
            for row in self._conn.execute(f"{_SELECT_ALL} ORDER BY yinjie"):
                yield _row_to_entry(row)
        except sqlite3.Error as exc:
            raise DatabaseUnavailableError(f"数据库操作失败：{exc}") from exc

    @_translate_db_errors
    def upsert(self, entry: PinyinEntry) -> None:
        """插入或覆盖单条记录。"""
        self._ensure_writable()
        _validate_entry(entry)
        with self._conn:
            self._conn.execute(
                _UPSERT_SQL, (entry.yinjie, entry.onset, entry.rhyme, entry.short)
            )

    @_translate_db_errors
    def upsert_many(self, entries: Iterable[PinyinEntry]) -> int:
        """批量插入或覆盖，单事务完成。

        Returns:
            写入的行数。
        """
        self._ensure_writable()
        rows = [
            (entry.yinjie, entry.onset, entry.rhyme, entry.short)
            for entry in _validated(entries)
        ]
        if not rows:
            return 0
        with self._conn:
            self._conn.executemany(_UPSERT_SQL, rows)
        return len(rows)

    @_translate_db_errors
    def replace_all(self, entries: Iterable[PinyinEntry]) -> int:
        """清空后写入全部记录，用于整库重建。

        Returns:
            写入的行数。
        """
        self._ensure_writable()
        rows = [
            (entry.yinjie, entry.onset, entry.rhyme, entry.short)
            for entry in _validated(entries)
        ]
        with self._conn:
            self._conn.execute("DELETE FROM pinyin_data")
            if rows:
                self._conn.executemany(_UPSERT_SQL, rows)
        return len(rows)

    @_translate_db_errors
    def delete(self, yinjie: str) -> bool:
        """删除一个音节的记录。

        Returns:
            是否真的删掉了记录。
        """
        self._ensure_writable()
        with self._conn:
            cursor = self._conn.execute(
                "DELETE FROM pinyin_data WHERE yinjie = ?", (yinjie,)
            )
        return cursor.rowcount > 0

    @_translate_db_errors
    def count(self) -> int:
        """返回记录总数。"""
        row = self._conn.execute("SELECT COUNT(*) AS n FROM pinyin_data").fetchone()
        return int(row["n"])


def _row_to_entry(row: sqlite3.Row) -> PinyinEntry:
    """把查询结果转换为领域对象。"""
    return PinyinEntry(
        row["yinjie"], row["onset"], row["rhyme"], row["short"]
    )


def _chunks(items: List[str], size: int) -> Iterator[List[str]]:
    """按固定大小切分查询键。"""
    for start in range(0, len(items), size):
        yield items[start:start + size]


def _validated(entries: Iterable[PinyinEntry]) -> Iterator[PinyinEntry]:
    """逐条校验后透传，避免为校验再建一个列表。"""
    for entry in entries:
        _validate_entry(entry)
        yield entry


def _prepare_entries(entries: Iterable[PinyinEntry]) -> List[PinyinEntry]:
    """校验全部记录，并拒绝重复的音节。"""
    validated = [
        PinyinEntry(entry.yinjie, entry.onset, entry.rhyme, entry.short)
        for entry in _validated(entries)
    ]
    yinjies = [entry.yinjie for entry in validated]
    if len(set(yinjies)) != len(yinjies):
        raise ValueError("存在重复的音节，请检查输入。")
    return validated


def _write_temp(path: Path, entries: List[PinyinEntry]) -> None:
    """把记录写入临时数据库文件。"""
    conn = open_connection(path, create=True)
    try:
        PinyinRepository(conn).upsert_many(entries)
    finally:
        conn.close()


def _discard_temp(path: Path) -> None:
    """删除临时文件及其边车文件（best-effort）。"""
    if path.exists():
        try:
            path.unlink()
        except OSError:
            pass
    _remove_sidecars(path)


def _remove_sidecars(path: Path) -> None:
    """删除 SQLite 的 -journal / -wal / -shm 边车文件（best-effort）。"""
    for suffix in ("-journal", "-wal", "-shm"):
        sidecar = path.with_name(path.name + suffix)
        try:
            sidecar.unlink()
        except FileNotFoundError:
            pass
        except OSError:
            pass


def _validate_entry(entry: PinyinEntry) -> None:
    """校验一条记录的基本格式。"""
    if not isinstance(entry.yinjie, str) or not entry.yinjie.strip():
        raise ValueError("音节不能为空。")
    if not isinstance(entry.onset, str) or not entry.onset.strip():
        raise ValueError(f"声部不能为空：{entry.yinjie}。")
    if not isinstance(entry.rhyme, str) or not entry.rhyme.strip():
        raise ValueError(f"韵部不能为空：{entry.yinjie}。")
    if not isinstance(entry.short, str):
        raise ValueError(f"短读必须是字符串：{entry.yinjie}。")
    if entry.short and len(split_morae(entry.short)) != 1:
        raise ValueError(f"短读必须是一拍：{entry.yinjie}。")
