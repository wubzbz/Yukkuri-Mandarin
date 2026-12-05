import sqlite3

import pytest

from yukkurimandarin.db import PinyinEntry, PinyinRepository, SchemaError, SCHEMA_VERSION


def _legacy_database(path, *, version, with_table=True):
    conn = sqlite3.connect(path)
    if with_table:
        conn.execute(
            "CREATE TABLE pinyin_data ("
            "yinjie TEXT NOT NULL, tone TEXT NOT NULL, hiragana TEXT NOT NULL, "
            "PRIMARY KEY (yinjie, tone)) WITHOUT ROWID"
        )
    conn.execute(f"PRAGMA user_version = {version}")
    conn.commit()
    conn.close()


def test_new_database_uses_current_version(tmp_path):
    path = tmp_path / "new.db"
    PinyinRepository.create(path, [PinyinEntry("a", "あ", "あ")])
    conn = sqlite3.connect(path)
    try:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
        columns = [row[1] for row in conn.execute("PRAGMA table_info(pinyin_data)")]
        assert columns == ["yinjie", "onset", "rhyme", "short"]
    finally:
        conn.close()


@pytest.mark.parametrize("version", [0, 1, 2])
def test_legacy_database_rejected(tmp_path, version):
    path = tmp_path / "legacy.db"
    _legacy_database(path, version=version)
    with pytest.raises(SchemaError, match="旧版拼音数据库"):
        PinyinRepository.open(path)


def test_legacy_readonly_rejected(tmp_path):
    path = tmp_path / "legacy.db"
    _legacy_database(path, version=1)
    with pytest.raises(SchemaError, match="旧版拼音数据库"):
        PinyinRepository.open(path, readonly=True)


def test_future_version_rejected(tmp_path):
    path = tmp_path / "future.db"
    _legacy_database(path, version=SCHEMA_VERSION + 1, with_table=False)
    with pytest.raises(SchemaError, match="高于当前代码"):
        PinyinRepository.open(path)


def test_empty_file_gets_schema(tmp_path):
    path = tmp_path / "empty.db"
    path.touch()
    with PinyinRepository.open(path) as repo:
        assert repo.count() == 0


def test_incomplete_v1_table_rejected(tmp_path):
    path = tmp_path / "v0.db"
    _legacy_database(path, version=0)
    with pytest.raises(SchemaError, match="旧版拼音数据库"):
        PinyinRepository.open(path)


def test_v3_marked_but_missing_columns_rejected(tmp_path):
    path = tmp_path / "bad.db"
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE pinyin_data ("
        "yinjie TEXT NOT NULL, tone TEXT NOT NULL, hiragana TEXT NOT NULL)"
    )
    conn.execute("PRAGMA user_version = 3")
    conn.commit()
    conn.close()
    with pytest.raises(SchemaError, match="缺少必需的列"):
        PinyinRepository.open(path)


def test_v3_marked_but_missing_table_rejected(tmp_path):
    path = tmp_path / "bad2.db"
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA user_version = 3")
    conn.commit()
    conn.close()
    with pytest.raises(SchemaError, match="缺少必需的列"):
        PinyinRepository.open(path)


def test_empty_file_readonly_rejected(tmp_path):
    path = tmp_path / "empty.db"
    path.touch()
    with pytest.raises(SchemaError, match="数据库为空"):
        PinyinRepository.open(path, readonly=True)
