import csv

import pytest

from yukkurimandarin.db import PinyinEntry, TransferError, read_table, write_table


@pytest.fixture
def entries():
    return [
        PinyinEntry("ni", "に", "い"),
        PinyinEntry("zi", "ず", "い", "ず"),
    ]


def test_csv_roundtrip(tmp_path, entries):
    path = tmp_path / "table.csv"
    assert write_table(entries, path) == 2
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.reader(handle))
    assert rows[0] == ["拼音", "声", "韵", "短读"]
    assert read_table(path) == entries


def test_short_may_be_empty(tmp_path):
    entries = [PinyinEntry("ni", "に", "い")]
    path = tmp_path / "table.csv"
    write_table(entries, path)
    assert read_table(path) == entries


def test_read_rejects_legacy_header(tmp_path):
    path = tmp_path / "legacy.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["拼音", "声", "韵"])
        writer.writerow(["ni", "に", "い"])
    with pytest.raises(TransferError):
        read_table(path)


def test_read_gbk_csv_wrapped(tmp_path):
    path = tmp_path / "gbk.csv"
    path.write_bytes("拼音,声,韵,短读\nni,に,い,\n".encode("gbk"))
    with pytest.raises(TransferError, match="读取表格失败"):
        read_table(path)


def test_header_allows_trailing_empty_column(tmp_path):
    path = tmp_path / "tail.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["拼音", "声", "韵", "短读", ""])
        writer.writerow(["ni", "に", "い", ""])
    assert read_table(path) == [PinyinEntry("ni", "に", "い")]


def test_read_bad_header(tmp_path):
    path = tmp_path / "bad.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["错误表头", "?", "?", "?"])
    with pytest.raises(TransferError):
        read_table(path)


def test_read_bad_columns(tmp_path):
    path = tmp_path / "bad.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["拼音", "声", "韵", "短读"])
        writer.writerow(["ni", "に", "い"])
    with pytest.raises(TransferError):
        read_table(path)


@pytest.mark.parametrize("row", [
    ["", "に", "い", ""],
    ["ni", "", "い", ""],
    ["ni", "に", "", ""],
])
def test_read_empty_cells(tmp_path, row):
    path = tmp_path / "bad.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["拼音", "声", "韵", "短读"])
        writer.writerow(row)
    with pytest.raises(TransferError):
        read_table(path)


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_table(tmp_path / "nope.csv")


def test_unsupported_suffix(tmp_path, entries):
    with pytest.raises(TransferError):
        write_table(entries, tmp_path / "table.txt")
    target = tmp_path / "table.txt"
    target.write_text("x", encoding="utf-8")
    with pytest.raises(TransferError):
        read_table(target)


def test_write_skips_empty_lines(tmp_path, entries):
    path = tmp_path / "table.csv"
    write_table(entries, path)
    with path.open("a", encoding="utf-8-sig", newline="") as handle:
        handle.write("\n")
    assert read_table(path) == entries


def test_xlsx_roundtrip(tmp_path, entries):
    pytest.importorskip("openpyxl")
    path = tmp_path / "table.xlsx"
    assert write_table(entries, path) == 2
    assert read_table(path) == entries


def test_xlsx_extra_columns_rejected(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    path = tmp_path / "extra.xlsx"
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.append(["拼音", "声", "韵", "短读", "多余"])
    sheet.append(["ni", "に", "い", "", "x"])
    workbook.save(path)
    with pytest.raises(TransferError):
        read_table(path)
