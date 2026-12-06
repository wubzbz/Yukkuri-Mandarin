"""轻声/实义“子”覆盖表的测试。"""

from __future__ import annotations

import pytest

from yukkurimandarin import text_convert
from yukkurimandarin.pipeline.hanzi import fill_pinyin
from yukkurimandarin.pipeline.neutral import (
    CONTEXT_DEPENDENT_WORDS,
    FULL_TONE_ZI_WORDS,
    NEUTRAL_WORDS,
    apply_overrides,
)
from yukkurimandarin.segments import Document


def _is_hanzi(text: str) -> bool:
    return all("\u4e00" <= char <= "\u9fff" for char in text)


def test_tables_are_well_formed():
    for word, indices in NEUTRAL_WORDS.items():
        assert word and _is_hanzi(word)
        assert indices
        assert all(0 <= index < len(word) for index in indices)
    for word, indices in FULL_TONE_ZI_WORDS.items():
        assert word and _is_hanzi(word)
        assert indices
        assert all(0 <= index < len(word) for index in indices)
        assert all(word[index] == "子" for index in indices)
    assert not set(NEUTRAL_WORDS) & set(FULL_TONE_ZI_WORDS)


def test_context_dependent_words_are_not_overridden():
    assert not CONTEXT_DEPENDENT_WORDS & set(NEUTRAL_WORDS)
    assert not CONTEXT_DEPENDENT_WORDS & set(FULL_TONE_ZI_WORDS)


@pytest.mark.parametrize("word", sorted(CONTEXT_DEPENDENT_WORDS))
def test_context_dependent_words_default_to_full_tone(word):
    doc = fill_pinyin(Document.from_text(word))
    assert 5 not in [syllable.tone for syllable in doc.syllables]


def test_apply_overrides_neutral():
    assert apply_overrides("爸爸", [("ba", 4), ("ba", 4)]) == [
        ("ba", 4),
        ("ba", 5),
    ]


def test_apply_overrides_full_tone_zi():
    assert apply_overrides("电子", [("dian", 4), ("zi", 5)]) == [
        ("dian", 4),
        ("zi", 3),
    ]


def test_apply_overrides_longest_match():
    assert apply_overrides(
        "电子商务", [("dian", 4), ("zi", 5), ("shang", 1), ("wu", 4)]
    ) == [("dian", 4), ("zi", 3), ("shang", 1), ("wu", 4)]


def test_apply_overrides_zi_at_start():
    assert apply_overrides(
        "子公司", [("zi", 5), ("gong", 1), ("si", 1)]
    ) == [("zi", 3), ("gong", 1), ("si", 1)]


def test_apply_overrides_leaves_unknown_untouched():
    pairs = [("dong", 1), ("xi", 1)]
    assert apply_overrides("东西", pairs) == pairs


def test_apply_overrides_length_mismatch():
    with pytest.raises(ValueError, match="文本与拼音数量不一致"):
        apply_overrides("爸爸", [("ba", 4)])


@pytest.mark.parametrize(
    "text, expected",
    [
        ("爸爸", [4, 5]),
        ("妈妈", [1, 5]),
        ("朋友", [2, 5]),
        ("休息", [1, 5]),
        ("豆腐", [4, 5]),
        ("电子", [4, 3]),
        ("孔子", [3, 3]),
        ("子公司", [3, 1, 1]),
        ("桌子", [1, 5]),
        ("东西", [1, 1]),
        ("地方", [4, 1]),
        ("爸爸妈妈", [4, 5, 1, 5]),
    ],
)
def test_fill_pinyin_applies_table(text, expected):
    doc = fill_pinyin(Document.from_text(text))
    assert [syllable.tone for syllable in doc.syllables] == expected


def test_fill_pinyin_sets_base_tone():
    doc = fill_pinyin(Document.from_text("爸爸"))
    assert [syllable.base_tone for syllable in doc.syllables] == [4, 5]


class _SplitTokenizer:
    def lcut(self, text: str) -> list[str]:
        return list(text)


def test_override_is_independent_of_segmentation():
    doc = fill_pinyin(
        Document.from_text("爸爸"), _SplitTokenizer()  # type: ignore[arg-type]
    )
    assert [syllable.tone for syllable in doc.syllables] == [4, 5]


@pytest.mark.parametrize(
    "text, expected",
    [
        ("爸爸", "ば'あ/ば"),
        ("妈妈", "/っまあ'ま"),
        ("朋友", "ぺん'よ/う"),
        ("休息", "/っしゅう'し"),
        ("豆腐", "ど'う/ふ"),
        ("电子", "/っでぃあ'ん/ず/い"),
        ("孔子", "こん'ず/い"),
        ("子公司", "'ず/いごんすい"),
        ("桌子", "/っずを'ず"),
        ("东西", "/っどんしい"),
        ("地方", "でぃ'/いふぁあん"),
    ],
)
def test_text_convert_neutral_words(text, expected):
    assert text_convert(text) == expected


def test_text_convert_without_accent_keeps_short_form():
    assert text_convert("爸爸", without_accent=True) == "ばあば"
