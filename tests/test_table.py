import csv

import pytest

from yukkurimandarin.db import PinyinEntry, read_table
from yukkurimandarin.formats import CSV_HEADERS
from yukkurimandarin.tablegen import table
from yukkurimandarin.tablegen.readings import READINGS, SHORT


def test_iter_rows():
    rows = list(table.iter_rows())
    assert len(rows) == 415
    assert rows[0] == ("a", "あ", "あ", "あ")
    assert rows[-1] == ("zuo", "ず", "を", "")
    assert ("zi", "ず", "い", "ず") in rows


def test_fill_csv_absolute(tmp_path):
    target = tmp_path / "table.csv"
    count = table.fill_csv(target)
    assert count == 415
    assert target.exists()
    with target.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.reader(handle))
    assert rows[0] == list(CSV_HEADERS)
    assert len(rows) == count + 1
    expected = [
        PinyinEntry(y, READINGS[y][0], READINGS[y][1], SHORT.get(y, ""))
        for y in sorted(READINGS)
    ]
    assert read_table(target) == expected


def test_fill_csv_default_name(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    count = table.fill_csv()
    target = tmp_path / "gr_yinjie_table.csv"
    assert target.exists()
    assert count == 415


def test_fill_csv_fixes_suffix(tmp_path):
    target = tmp_path / "table.txt"
    table.fill_csv(target)
    assert (tmp_path / "table.csv").exists()
    assert not target.exists()


def test_fill_xlsx(monkeypatch, tmp_path):
    pytest.importorskip("openpyxl")
    target = tmp_path / "table.xlsx"
    count = table.fill_xlsx(target)
    assert target.exists()
    assert count == 415
    expected = [
        PinyinEntry(y, READINGS[y][0], READINGS[y][1], SHORT.get(y, ""))
        for y in sorted(READINGS)
    ]
    assert read_table(target) == expected
