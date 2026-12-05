"""数据库结构与版本。

schema v3 存每个音节的声/韵读法和可选的轻声短读；声调映射与音声记号由
代码固定生成。更早的 schema（v2 及以前）不再支持，也不提供迁移。
"""

from __future__ import annotations

import sqlite3

from .errors import SchemaError

#: 当前代码使用的 schema 版本，写入 ``PRAGMA user_version``
SCHEMA_VERSION = 3

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS pinyin_data (
    yinjie TEXT NOT NULL,
    onset  TEXT NOT NULL,
    rhyme  TEXT NOT NULL,
    short  TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (yinjie)
) WITHOUT ROWID
"""

_LEGACY_MESSAGE = (
    "旧版拼音数据库（schema v2 及更早）不再支持：数据库现在只存声/韵/短读，"
    "声调映射由代码固定。请用 "
    "`python -m yukkurimandarin.tools.build_db <路径>` 重新生成数据库。"
)


def create_schema(conn: sqlite3.Connection) -> None:
    """创建当前版本的表结构。

    表以 ``yinjie`` 为主键（WITHOUT ROWID），每个音节一行声/韵/短读。

    Args:
        conn: 可写连接。
    """
    conn.execute(_SCHEMA_SQL)
    conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")


def migrate(conn: sqlite3.Connection) -> None:
    """把数据库迁移到 :data:`SCHEMA_VERSION`。

    只支持两种情况：空文件（v0、无表）建表，或已经是当前版本。任何旧结构
    都会直接报错，不做数据迁移。

    Args:
        conn: 可写连接。

    Raises:
        SchemaError: 版本高于当前代码，或遇到不再支持的旧结构。
    """
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    if version == SCHEMA_VERSION:
        return
    if version > SCHEMA_VERSION:
        raise SchemaError(
            f"数据库版本 {version} 高于当前代码支持的版本 {SCHEMA_VERSION}。"
        )
    if version != 0 or _table_names(conn):
        raise SchemaError(_LEGACY_MESSAGE)
    create_schema(conn)


def check_version(version: int) -> None:
    """校验只读打开的数据库版本。

    Args:
        version: ``PRAGMA user_version`` 读出的版本号。

    Raises:
        SchemaError: 版本不是当前版本。
    """
    if version == SCHEMA_VERSION:
        return
    if version > SCHEMA_VERSION:
        raise SchemaError(
            f"数据库版本 {version} 高于当前代码支持的版本 {SCHEMA_VERSION}。"
        )
    raise SchemaError(_LEGACY_MESSAGE)


def _table_names(conn: sqlite3.Connection) -> set[str]:
    """返回数据库中的表名集合。"""
    return {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
    }
