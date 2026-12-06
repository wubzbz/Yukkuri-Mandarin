import sqlite3

import pytest

from yukkurimandarin import Config, Converter, NonHanziModes, pinyin_convert, text_convert
from yukkurimandarin.db import PinyinEntry, PinyinRepository, SchemaError


def test_text_convert_empty():
    assert text_convert("") == ""


def test_text_convert_invalid_input():
    with pytest.raises(ValueError, match="参数sentence必须是字符串: 2"):
        text_convert(2)  # type: ignore[arg-type]


def test_text_convert_basic(mock_config):
    assert text_convert("你好", config=mock_config) == "にい'はお"


def test_text_convert_without_accent(mock_config):
    assert (
        text_convert("你好", without_accent=True, config=mock_config)
        == "にいはお"
    )


def test_text_convert_yi(mock_config):
    assert (
        text_convert("一天", without_accent=True, config=mock_config)
        == "いいてやん"
    )


def test_text_convert_punctuation(mock_config):
    assert (
        text_convert("你好，世界！", config=mock_config)
        == "にい'はお、す'/いじ'え。"
    )


def test_text_convert_multiple_runs_continue_phrase(mock_config):
    # 空格被忽略；两个汉字 run 应连成同一条低音链，而不是各自重新起句
    assert text_convert("好 好", config=mock_config) == "'は/お/は/お"


def test_text_convert_kept_punctuation_restarts(mock_config):
    assert text_convert("好，好", config=mock_config) == "'は/お、'は/お"


def test_pinyin_convert_cut_resets_phrase(mock_config):
    assert pinyin_convert("bad3 ma5", error="@", config=mock_config) == "@'ま"
    assert (
        pinyin_convert("ma3 bad3 ma5", error="@", config=mock_config)
        == "'ま/あ@'ま"
    )


def test_pinyin_convert_keep_without_tone():
    assert pinyin_convert("ha", error="keep") == "ha"


@pytest.mark.parametrize(("text", "expected"), [
    ("桌子", "/っずを'ず"),
    ("椅子", "'い/いず"),
    ("石头", "すい'と"),
    ("北京", "'べ/いじん"),
    ("你好", "にい'はお"),
    ("好人", "'は/お/れん"),
    ("养鱼", "'や/あ/ん/ゆう"),
    ("大家", "だ'/あじゃあ"),
    ("差不多", "つ'あ/ぶでを"),
])
def test_text_convert_examples(text, expected, mock_config):
    # 端到端：固定测试数据库 + 短读 + 记号合成
    assert text_convert(text, config=mock_config) == expected


def test_short_form_comes_from_database(tmp_path):
    path = tmp_path / "db.db"
    PinyinRepository.create(path, [
        PinyinEntry("zhuo", "ず", "を"),
        PinyinEntry("zi", "ず", "い"),
    ])
    config = Config(database=path)
    # 没有短读：子 读两拍
    assert text_convert("桌子", config=config) == "/っずを'ず/い"
    with PinyinRepository.open(path) as repo:
        repo.upsert(PinyinEntry("zi", "ず", "い", "ず"))
    # 补上短读后压成一拍
    assert text_convert("桌子", config=config) == "/っずを'ず"


def test_pinyin_convert():
    assert pinyin_convert(", . ; ? invalid invalid1 ", error="@") == "、。,?@@"


def test_pinyin_convert_empty():
    assert pinyin_convert("") == ""


def test_pinyin_convert_without_accent(mock_config):
    assert (
        pinyin_convert("ni3 hao3", without_accent=True, config=mock_config)
        == "にいはお"
    )


def test_converter_reuse(mock_config):
    with Converter(mock_config) as converter:
        first = converter.text_convert("你好")
        second = converter.text_convert("你好")
        assert first == second


def test_converter_custom_database(tmp_path):
    path = tmp_path / "mine.db"
    PinyinRepository.create(path, [PinyinEntry("ni", "に", "い")])
    assert text_convert("你好", config=Config(database=path)) == "にい"


def test_converter_rejects_legacy_database(tmp_path):
    path = tmp_path / "legacy.db"
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE pinyin_data ("
        "yinjie TEXT NOT NULL, tone TEXT NOT NULL, hiragana TEXT NOT NULL)"
    )
    conn.execute("PRAGMA user_version = 1")
    conn.commit()
    conn.close()

    with pytest.raises(SchemaError, match="旧版拼音数据库"):
        text_convert("你好", config=Config(database=path))


def test_default_tokenizer_is_cached(monkeypatch):
    from yukkurimandarin import api

    calls = []
    monkeypatch.setattr(api, "_TOKENIZER_INITIALIZED", False, raising=False)
    monkeypatch.setattr(api, "_DEFAULT_TOKENIZER", None, raising=False)

    def factory():
        calls.append(1)
        return object()

    monkeypatch.setattr(api, "_create_tokenizer", factory)
    first = api._default_tokenizer()
    second = api._default_tokenizer()
    assert first is second
    assert len(calls) == 1


def test_text_convert_non_hanzi_skips_resources(monkeypatch, tmp_path):
    from yukkurimandarin import api

    monkeypatch.setattr(api, "_TOKENIZER_INITIALIZED", False, raising=False)
    monkeypatch.setattr(api, "_DEFAULT_TOKENIZER", None, raising=False)
    calls = []

    def factory():
        calls.append(1)
        return object()

    monkeypatch.setattr(api, "_create_tokenizer", factory)
    config = Config(database=tmp_path / "missing.db")
    assert text_convert("abc", config=config) == ""
    assert text_convert("，。", config=config) == "、。"
    assert calls == []


def test_pinyin_convert_zero_tone_is_neutral(tmp_path):
    path = tmp_path / "db.db"
    PinyinRepository.create(path, [PinyinEntry("ma", "ま", "あ", "ま")])
    # ma 的短读是「ま」，轻声时压成一拍；句首轻声读低
    assert pinyin_convert("ma0", config=Config(database=path)) == "'ま"


def test_pinyin_convert_keep_error(tmp_path):
    path = tmp_path / "db.db"
    PinyinRepository.create(path, [])
    assert pinyin_convert("bad1", error="keep", config=Config(database=path)) == "bad"


def test_pinyin_convert_unknown_syllable_splits_run(tmp_path):
    path = tmp_path / "db.db"
    PinyinRepository.create(path, [PinyinEntry("ni", "に", "い")])
    result = pinyin_convert(
        "ni3 bad1 ni3", error="@", config=Config(database=path)
    )
    assert result == "'に/い@'に/い"


def test_without_accent_preserves_kept_text():
    config = Config(non_hanzi=NonHanziModes(global_mode="keep"))
    assert text_convert("a_b", config=config, without_accent=True) == "a_b"
    assert text_convert("ア", config=config, without_accent=True) == "ア"
