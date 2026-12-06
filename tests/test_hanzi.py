import logging
from dataclasses import replace

import pytest

from yukkurimandarin.db import PinyinEntry, PinyinRepository
from yukkurimandarin.pipeline.hanzi import fill_moras, fill_pinyin
from yukkurimandarin.segments import Document


def test_fill_pinyin_without_tokenizer():
    doc = fill_pinyin(Document.from_text("你好"))
    assert [(s.syllable, s.tone, s.base_tone) for s in doc.syllables] == [
        ("ni", 3, 3),
        ("hao", 3, 3),
    ]


def test_fill_pinyin_skips_non_hanzi():
    doc = fill_pinyin(Document.from_text("你好abc"))
    assert [s.char for s in doc.syllables] == ["你", "好"]
    assert all(s.syllable for s in doc.syllables)


def test_fill_pinyin_with_jieba():
    jieba = pytest.importorskip("jieba")
    jieba.setLogLevel(logging.WARNING)
    tokenizer = jieba.Tokenizer()
    doc = fill_pinyin(Document.from_text("有一个人前来买瓜"), tokenizer)
    assert [s.char for s in doc.syllables] == list("有一个人前来买瓜")
    assert all(s.syllable for s in doc.syllables)


def make_db(tmp_path, entries):
    path = tmp_path / "test.db"
    PinyinRepository.create(path, entries)
    return path


def test_fill_moras(tmp_path):
    path = make_db(
        tmp_path,
        [PinyinEntry("ni", "に", "い"), PinyinEntry("hao", "は", "お")],
    )
    doc = fill_pinyin(Document.from_text("你好"))
    with PinyinRepository.open(path, readonly=True) as repo:
        doc = fill_moras(doc, repo)
    assert ["".join(m.kana for m in s.moras) for s in doc.syllables] == [
        "にい",
        "はお",
    ]
    assert [[m.level for m in s.moras] for s in doc.syllables] == [
        ["L", "L"],
        ["L", "L"],
    ]


def test_fill_moras_missing_syllable_is_empty(tmp_path):
    path = make_db(tmp_path, [PinyinEntry("ni", "に", "い")])
    doc = fill_pinyin(Document.from_text("你好"))
    with PinyinRepository.open(path, readonly=True) as repo:
        doc = fill_moras(doc, repo)
    assert doc.syllables[0].moras
    assert doc.syllables[1].moras == ()


def test_fill_moras_multiple_runs(tmp_path):
    path = make_db(
        tmp_path,
        [
            PinyinEntry("ni", "に", "い"),
            PinyinEntry("hao", "は", "お"),
            PinyinEntry("shi", "す", "い"),
            PinyinEntry("jie", "じ", "え"),
        ],
    )
    doc = fill_pinyin(Document.from_text("你好，世界"))
    with PinyinRepository.open(path, readonly=True) as repo:
        doc = fill_moras(doc, repo)
    assert ["".join(m.kana for m in s.moras) for s in doc.syllables] == [
        "にい",
        "はお",
        "すい",
        "じえ",
    ]


def test_fill_moras_short_neutral(tmp_path):
    path = make_db(
        tmp_path,
        [PinyinEntry("hao", "は", "お"), PinyinEntry("zi", "ず", "い", "ず")],
    )
    doc = fill_pinyin(Document.from_text("好子"))
    doc = doc.with_syllables([
        # 好 变调后是 2 声，但原调是 3 声；轻声定性必须看原调
        replace(doc.syllables[0], syllable="hao", tone=2, base_tone=3),
        replace(doc.syllables[1], syllable="zi", tone=5, base_tone=5),
    ])
    with PinyinRepository.open(path, readonly=True) as repo:
        doc = fill_moras(doc, repo)
    assert [m.kana for m in doc.syllables[1].moras] == ["ず"]
    # 前字原调 3 声 → 轻声读高
    assert doc.syllables[1].moras[0].level == "H"


def test_fill_moras_neutral_without_short_form(tmp_path):
    path = make_db(tmp_path, [PinyinEntry("men", "め", "ん")])
    doc = fill_pinyin(Document.from_text("们"))
    doc = doc.with_syllables([
        replace(doc.syllables[0], syllable="men", tone=5, base_tone=1)
    ])
    with PinyinRepository.open(path, readonly=True) as repo:
        doc = fill_moras(doc, repo)
    # 「们」没有短读形：整段低音（前字 1 声）
    assert [m.kana for m in doc.syllables[0].moras] == ["め", "ん"]
    assert [m.level for m in doc.syllables[0].moras] == ["L", "L"]


def test_fill_moras_length_mismatch():
    class ShortRepository:
        def get_many(self, keys):
            return []

    doc = fill_pinyin(Document.from_text("你好"))
    with pytest.raises(ValueError, match="批量查询结果数量不一致"):
        fill_moras(doc, ShortRepository())  # type: ignore[arg-type]


def test_fill_pinyin_length_mismatch(monkeypatch):
    import yukkurimandarin.pipeline.hanzi as module

    monkeypatch.setattr(module, "to_syllables", lambda words: [])
    with pytest.raises(ValueError, match="拼音数量与汉字数量不一致"):
        module.fill_pinyin(Document.from_text("你好"))
