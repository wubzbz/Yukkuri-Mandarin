import sqlite3

import pytest

from yukkurimandarin.db import (
    BUNDLED_DB_PATH,
    DatabaseUnavailableError,
    PinyinEntry,
    PinyinRepository,
    ReadOnlyDatabaseError,
)
from yukkurimandarin.tablegen.readings import READINGS, SHORT


@pytest.fixture
def entries():
    return [
        PinyinEntry("ni", "に", "い"),
        PinyinEntry("hao", "は", "お"),
        PinyinEntry("liang", "りあ", "ん"),
    ]


@pytest.fixture
def db_path(tmp_path, entries):
    path = tmp_path / "test.db"
    PinyinRepository.create(path, entries)
    return path


def test_create_and_count(db_path):
    with PinyinRepository.open(db_path, readonly=True) as repo:
        assert repo.count() == 3


def test_get(db_path, entries):
    with PinyinRepository.open(db_path, readonly=True) as repo:
        assert repo.get("ni") == entries[0]
        assert repo.get("none") is None


def test_get_many_preserves_order(db_path, entries):
    with PinyinRepository.open(db_path, readonly=True) as repo:
        result = repo.get_many(["ni", "xx", "hao"])
        assert result[0] == entries[0]
        assert result[1] is None
        assert result[2] == entries[1]


def test_get_many_empty(db_path):
    with PinyinRepository.open(db_path, readonly=True) as repo:
        assert repo.get_many([]) == []


def test_get_many_chunked(db_path):
    with PinyinRepository.open(db_path) as repo:
        repo.upsert_many(
            [PinyinEntry(f"y{index}", "あ", "あ") for index in range(900)]
        )
    keys = [f"y{index}" for index in range(900)]
    with PinyinRepository.open(db_path, readonly=True) as repo:
        result = repo.get_many(keys)
    assert [entry.yinjie if entry else None for entry in result] == keys


def test_iter_all(db_path):
    with PinyinRepository.open(db_path, readonly=True) as repo:
        assert len(list(repo.iter_all())) == 3


def test_upsert(db_path):
    with PinyinRepository.open(db_path) as repo:
        repo.upsert(PinyinEntry("ni", "に", "いー"))
        entry = repo.get("ni")
        assert entry is not None
        assert entry.rhyme == "いー"
        assert repo.count() == 3


def test_upsert_many(db_path):
    with PinyinRepository.open(db_path) as repo:
        count = repo.upsert_many([
            PinyinEntry("a", "あ", "あ"),
            PinyinEntry("ni", "に", "いー"),
        ])
        assert count == 2
        entry = repo.get("ni")
        assert entry is not None
        assert entry.rhyme == "いー"
        assert repo.get("a") is not None


def test_replace_all(db_path):
    with PinyinRepository.open(db_path) as repo:
        count = repo.replace_all([PinyinEntry("a", "あ", "あ")])
        assert count == 1
        assert repo.count() == 1
        assert repo.get("a") is not None


def test_delete(db_path):
    with PinyinRepository.open(db_path) as repo:
        assert repo.delete("hao") is True
        assert repo.delete("hao") is False
        assert repo.count() == 2


def test_short_is_stored(db_path):
    with PinyinRepository.open(db_path) as repo:
        repo.upsert(PinyinEntry("zi", "ず", "い", "ず"))
        entry = repo.get("zi")
        assert entry is not None
        assert entry.short == "ず"


def test_create_rejects_duplicate_yinjie(tmp_path):
    path = tmp_path / "dup.db"
    with pytest.raises(ValueError, match="重复的音节"):
        PinyinRepository.create(
            path,
            [PinyinEntry("ni", "に", "い"), PinyinEntry("ni", "に", "いー")],
        )


def test_create_existing_fails(db_path):
    with pytest.raises(FileExistsError):
        PinyinRepository.create(db_path, [])


def test_create_overwrite(db_path):
    PinyinRepository.create(db_path, [PinyinEntry("a", "あ", "あ")], overwrite=True)
    with PinyinRepository.open(db_path, readonly=True) as repo:
        assert repo.count() == 1


def test_create_overwrite_failure_keeps_old(db_path, entries):
    with pytest.raises(ValueError):
        PinyinRepository.create(
            db_path, [PinyinEntry("x", "", "x")], overwrite=True
        )
    with PinyinRepository.open(db_path, readonly=True) as repo:
        assert repo.count() == 3
        assert repo.get("ni") == entries[0]
    assert not [p for p in db_path.parent.iterdir() if p.name.endswith(".tmp")]


@pytest.mark.parametrize("entry", [
    PinyinEntry("", "あ", "あ"),
    PinyinEntry("a", "", "あ"),
    PinyinEntry("a", "あ", ""),
    PinyinEntry("a", " ", " "),
])
def test_invalid_entry(db_path, entry):
    with PinyinRepository.open(db_path) as repo:
        with pytest.raises(ValueError):
            repo.upsert(entry)


def test_short_must_be_one_mora(db_path):
    with PinyinRepository.open(db_path) as repo:
        with pytest.raises(ValueError, match="短读必须是一拍"):
            repo.upsert(PinyinEntry("zi", "ず", "い", "ずい"))


def test_get_many_rejects_single_string(db_path):
    with PinyinRepository.open(db_path, readonly=True) as repo:
        with pytest.raises(TypeError):
            repo.get_many("ni")  # type: ignore[arg-type]


def test_read_only_rejects_writes(db_path):
    with PinyinRepository.open(db_path, readonly=True) as repo:
        with pytest.raises(ReadOnlyDatabaseError):
            repo.upsert(PinyinEntry("a", "あ", "あ"))


def test_create_bundled_rejected():
    with pytest.raises(ReadOnlyDatabaseError):
        PinyinRepository.create(BUNDLED_DB_PATH, [], overwrite=True)


def test_bundled_open_is_forced_readonly():
    with PinyinRepository.open(BUNDLED_DB_PATH) as repo:
        with pytest.raises(ReadOnlyDatabaseError):
            repo.upsert(PinyinEntry("a", "あ", "あ"))


def test_bundled_database_contains_all_syllables():
    with PinyinRepository.open() as repo:
        assert repo.count() == len(READINGS)
        entry = repo.get("ni")
        assert entry is not None
        assert (entry.onset, entry.rhyme) == READINGS["ni"]
        zi = repo.get("zi")
        assert zi is not None
        assert zi.short == SHORT.get("zi", "")


def test_is_bundled_path(db_path):
    from yukkurimandarin.db.connection import is_bundled_path

    assert is_bundled_path(BUNDLED_DB_PATH)
    assert not is_bundled_path(db_path)


def test_create_uses_delete_journal(db_path):
    conn = sqlite3.connect(db_path)
    try:
        assert conn.execute("PRAGMA journal_mode").fetchone()[0].lower() == "delete"
    finally:
        conn.close()

    with PinyinRepository.open(db_path, readonly=True) as repo:
        assert repo.count() == 3
    sidecars = [
        path.name
        for path in db_path.parent.iterdir()
        if path.name.endswith(("-wal", "-shm"))
    ]
    assert sidecars == []


def test_corrupt_database_wrapped(tmp_path):
    path = tmp_path / "broken.db"
    path.write_bytes(b"not a database")
    with pytest.raises(DatabaseUnavailableError):
        PinyinRepository.open(path, readonly=True)


def test_closed_repository_wraps_errors(db_path):
    repo = PinyinRepository.open(db_path)
    repo.close()
    with pytest.raises(DatabaseUnavailableError):
        repo.get("ni")
    with pytest.raises(DatabaseUnavailableError):
        list(repo.iter_all())
