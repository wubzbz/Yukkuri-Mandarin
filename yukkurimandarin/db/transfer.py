"""表格文件与 :class:`PinyinEntry` 之间的转换。

按文件后缀自动分派：``.csv`` 与 ``.xlsx``。
CSV 使用 UTF-8 with BOM，方便 Excel 直接打开；xlsx 依赖可选的 openpyxl，
在真正读写时才导入。
"""

from __future__ import annotations

import csv
import zipfile
from pathlib import Path
from typing import Any, Iterable, List, Optional, Sequence, Union

from ..formats import CSV_HEADERS
from .errors import MissingDependencyError, TransferError
from .models import PinyinEntry


def read_table(path: Union[str, Path]) -> List[PinyinEntry]:
    """读取表格文件。

    Args:
        path: ``.csv`` 或 ``.xlsx`` 文件路径。

    Returns:
        文件中的全部记录。

    Raises:
        TransferError: 后缀不支持、表头不匹配或内容格式错误。
        MissingDependencyError: 读取 .xlsx 但未安装 openpyxl。
        FileNotFoundError: 文件不存在。
    """
    target = Path(path)
    if not target.exists():
        raise FileNotFoundError(f"文件不存在：{target}")
    suffix = target.suffix.lower()
    try:
        if suffix == ".csv":
            return _read_csv(target)
        if suffix == ".xlsx":
            return _read_xlsx(target)
    except TransferError:
        raise
    except (UnicodeDecodeError, csv.Error, OSError, zipfile.BadZipFile) as exc:
        raise TransferError(
            f"读取表格失败：{target}（{exc}）；CSV 请保存为 UTF-8 编码。"
        ) from exc
    raise TransferError(f"不支持的文件类型：{target.suffix!r}，仅支持 .csv / .xlsx。")


def write_table(entries: Iterable[PinyinEntry], path: Union[str, Path]) -> int:
    """写出表格文件。

    Args:
        entries: 要写出的记录；可为迭代器，便于流式导出。
        path: ``.csv`` 或 ``.xlsx`` 文件路径。

    Returns:
        写出的数据行数（不含表头）。

    Raises:
        TransferError: 后缀不支持。
        MissingDependencyError: 写出 .xlsx 但未安装 openpyxl。
    """
    target = Path(path)
    suffix = target.suffix.lower()
    if suffix == ".csv":
        return _write_csv(entries, target)
    if suffix == ".xlsx":
        return _write_xlsx(entries, target)
    raise TransferError(f"不支持的文件类型：{target.suffix!r}，仅支持 .csv / .xlsx。")


def _read_csv(path: Path) -> List[PinyinEntry]:
    """读取 CSV 文件。"""
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        _check_header(next(reader, None))
        entries: List[PinyinEntry] = []
        for line_no, row in enumerate(reader, 2):
            if not row or all(not cell.strip() for cell in row):
                continue
            entries.append(_make_entry(row, line_no))
        return entries


def _write_csv(entries: Iterable[PinyinEntry], path: Path) -> int:
    """写出 CSV 文件。"""
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(CSV_HEADERS)
        count = 0
        for entry in entries:
            writer.writerow([entry.yinjie, entry.onset, entry.rhyme, entry.short])
            count += 1
    return count


def _read_xlsx(path: Path) -> List[PinyinEntry]:
    """读取 xlsx 文件，仅在调用时导入 openpyxl。"""
    openpyxl = _load_openpyxl()
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        rows = workbook.active.iter_rows(values_only=True)
        _check_header(next(rows, None))
        entries: List[PinyinEntry] = []
        for line_no, row in enumerate(rows, 2):
            cells = ["" if cell is None else str(cell) for cell in row or ()]
            if not any(cells):
                continue
            entries.append(_make_entry(_normalize_cells(cells, line_no), line_no))
        return entries
    finally:
        workbook.close()


def _normalize_cells(cells: List[str], line_no: int) -> List[str]:
    """把 xlsx 行补齐/裁剪成四列；多余的非空列视为格式错误。"""
    if len(cells) > len(CSV_HEADERS):
        if any(cell for cell in cells[len(CSV_HEADERS):]):
            raise TransferError(f"第 {line_no} 行包含多余列：{cells!r}。")
        cells = cells[:len(CSV_HEADERS)]
    if len(cells) < len(CSV_HEADERS):
        cells = cells + [""] * (len(CSV_HEADERS) - len(cells))
    return cells


def _write_xlsx(entries: Iterable[PinyinEntry], path: Path) -> int:
    """写出 xlsx 文件，仅在调用时导入 openpyxl。"""
    openpyxl = _load_openpyxl()
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.append(list(CSV_HEADERS))
    count = 0
    for entry in entries:
        sheet.append([entry.yinjie, entry.onset, entry.rhyme, entry.short])
        count += 1
    workbook.save(path)
    return count


def _load_openpyxl() -> Any:
    """导入可选的 openpyxl，缺失时给出明确异常。"""
    try:
        import openpyxl
    except ImportError as exc:
        raise MissingDependencyError(
            "未安装 openpyxl，请执行 pip install openpyxl 后再读写 xlsx。"
        ) from exc
    return openpyxl


def _check_header(header: Optional[Sequence[object]]) -> None:
    """校验表头；忽略尾部的空列（xlsx 常有样式造成的空列）。"""
    actual = _trim_trailing_empty(header)
    if actual != CSV_HEADERS:
        raise TransferError(f"表头不匹配：期望 {CSV_HEADERS}，实际 {actual}。")


def _trim_trailing_empty(cells: Optional[Sequence[object]]) -> tuple[str, ...]:
    """去掉尾部的 None / 空字符串，其余转成字符串。"""
    items = ["" if cell is None else str(cell) for cell in cells or ()]
    while items and not items[-1].strip():
        items.pop()
    return tuple(items)


def _make_entry(cells: List[str], line_no: int) -> PinyinEntry:
    """把一行单元格转换为记录。"""
    if len(cells) != len(CSV_HEADERS):
        raise TransferError(f"第 {line_no} 行列数不正确：{cells!r}。")
    yinjie, onset, rhyme, short = (cell.strip() for cell in cells)
    if not yinjie or not onset or not rhyme:
        raise TransferError(f"第 {line_no} 行缺少音节、声部或韵部。")
    return PinyinEntry(yinjie, onset, rhyme, short)
