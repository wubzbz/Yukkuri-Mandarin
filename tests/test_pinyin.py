import pytest

from yukkurimandarin.mora import Level
from yukkurimandarin.phonology.pinyin import (
    neutral_level,
    split_tone,
    to_syllables,
    tone_levels,
)


@pytest.mark.parametrize("words, expected", [
    ([], []),
    (["你好"], [("ni", 3), ("hao", 3)]),
    (["一个"], [("yi", 2), ("ge", 4)]),
    (["银行", "重庆"], [("yin", 2), ("hang", 2), ("chong", 2), ("qing", 4)]),
    (["嗯"], [("n", 2)]),
    (["衣", "裳"], [("yi", 1), ("shang", 5)]),
])
def test_to_syllables(words, expected):
    assert to_syllables(words) == expected


def test_to_syllables_rejects_non_hanzi():
    with pytest.raises(ValueError):
        to_syllables(["abc"])


@pytest.mark.parametrize("pinyin, expected", [
    ("ni1", ("ni", 1)),
    ("ma5", ("ma", 5)),
    ("bu4", ("bu", 4)),
])
def test_split_tone(pinyin, expected):
    assert split_tone(pinyin) == expected


@pytest.mark.parametrize("pinyin", ["ni", "", "ni6"])
def test_split_tone_invalid(pinyin):
    with pytest.raises(ValueError):
        split_tone(pinyin)


@pytest.mark.parametrize(("tone", "onset", "rhyme", "expected"), [
    (1, 1, 1, ("H", "H")),
    (1, 2, 1, ("H", "H", "H")),
    (2, 1, 1, ("L", "H")),
    (2, 2, 1, ("L", "L", "H")),
    (2, 1, 2, ("L", "H", "H")),
    (3, 2, 2, ("L", "L", "L", "L")),
    (4, 1, 1, ("H", "L")),
    (4, 2, 1, ("H", "H", "L")),
    (4, 1, 2, ("H", "L", "L")),
])
def test_tone_levels(tone, onset, rhyme, expected):
    assert tone_levels(tone, onset, rhyme) == expected


def test_neutral_levels():
    assert tone_levels(5, 1, 1, neutral="H") == ("H", "H")
    assert tone_levels(5, 1, 1, neutral="L") == ("L", "L")
    assert tone_levels(5, 0, 1, neutral="H") == ("H",)
    assert tone_levels(5, 0, 0) == ()


def test_tone_levels_rejects_bad_tone():
    with pytest.raises(ValueError, match="声调必须是 1–5"):
        tone_levels(0, 1, 1)


@pytest.mark.parametrize(("previous", "expected"), [
    (0, "L"),
    (1, "L"),
    (2, "L"),
    (3, "H"),
    (4, "L"),
    (5, "L"),
])
def test_neutral_level(previous: int, expected: Level) -> None:
    assert neutral_level(previous) == expected
