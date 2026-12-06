"""默认音节表与音声记号合成。

本文件只测「数据表 + 记号层」；数据库、短读与管线端到端行为见
``test_api.py`` / ``test_hanzi.py``。
"""

from __future__ import annotations

import pytest

from yukkurimandarin.mora import Level, Mora, split_morae
from yukkurimandarin.phonology.notation import build_moras, render_run
from yukkurimandarin.tablegen.readings import READINGS, SHORT

_SMALL = frozenset("ゃゅょぁぃぅぇぉゎ")

#: 记号层测试专用的固定音节表；不读取 tablegen.readings，避免数据调整时改测试。
_TEST_READINGS = {
    "ba": ("ば", "あ"),
    "bei": ("べ", "い"),
    "bu": ("ぶ", "う"),
    "cha": ("つ", "あ"),
    "da": ("だ", "あ"),
    "dang": ("だ", "あん"),
    "duo": ("で", "を"),
    "guang": ("ぐ", "あん"),
    "hao": ("は", "お"),
    "jia": ("じゃ", "あ"),
    "jie": ("じ", "え"),
    "jing": ("じ", "ん"),
    "ke": ("け", "え"),
    "liang": ("りあ", "ん"),
    "ni": ("に", "い"),
    "ren": ("れ", "ん"),
    "shang": ("さ", "あん"),
    "shi": ("す", "い"),
    "tou": ("と", "う"),
    "tui": ("て", "うい"),
    "wo": ("う", "お"),
    "yang": ("や", "あん"),
    "yi": ("い", "い"),
    "yu": ("ゆ", "う"),
    "zhuo": ("ず", "を"),
    "zi": ("ず", "い"),
}

_TEST_SHORT = {"ba": "ば", "bu": "ぶ", "tou": "と", "zi": "ず"}


def syllables() -> tuple[str, ...]:
    """返回全部合法音节（不含声调），顺序稳定。"""
    return tuple(READINGS)


def _moras(yinjie: str, tone: int, previous: int) -> tuple[Mora, ...]:
    """按 pipeline 的规则展开一个音节（含短轻声）。"""
    if tone == 5:
        short = SHORT.get(yinjie)
        if short is not None:
            return build_moras("", short, tone, previous_tone=previous)
    onset, rhyme = READINGS[yinjie]
    return build_moras(onset, rhyme, tone, previous_tone=previous)


def _test_moras(yinjie: str, tone: int, previous: int) -> tuple[Mora, ...]:
    """用测试专用固定表展开音节，不受生产数据调整影响。"""
    if tone == 5 and yinjie in _TEST_SHORT:
        return build_moras(
            "", _TEST_SHORT[yinjie], tone, previous_tone=previous
        )
    onset, rhyme = _TEST_READINGS[yinjie]
    return build_moras(onset, rhyme, tone, previous_tone=previous)


def render_word(word: tuple[tuple[str, int], ...]) -> str:
    """按词渲染；previous_tone 取前一项的声调。"""
    groups = []
    previous = 0
    for yinjie, tone in word:
        groups.append(_test_moras(yinjie, tone, previous))
        previous = tone
    return render_run(groups)


def test_syllable_table_is_complete() -> None:
    assert syllables()
    assert all(syllables())
    assert len(set(syllables())) == len(syllables())


@pytest.mark.parametrize("yinjie", syllables())
def test_every_syllable_has_onset_and_rhyme(yinjie: str) -> None:
    onset, rhyme = READINGS[yinjie]
    assert onset
    assert rhyme
    assert split_morae(onset)
    assert split_morae(rhyme)


def test_split_morae_keeps_youon() -> None:
    assert split_morae("びゃお") == ("びゃ", "お")
    assert split_morae("じいん") == ("じ", "い", "ん")
    assert split_morae("ばあん") == ("ば", "あ", "ん")
    assert split_morae("しぇ") == ("しぇ",)
    assert split_morae("でぃ") == ("でぃ",)


def test_short_forms_are_single_mora() -> None:
    assert SHORT
    for yinjie, mora in SHORT.items():
        assert yinjie in READINGS
        assert len(split_morae(mora)) == 1


@pytest.mark.parametrize(("onset", "rhyme", "tone", "expected"), [
    ("りあ", "ん", 2, ["L", "L", "H"]),
    ("りあ", "ん", 4, ["H", "H", "L"]),
    ("だ", "あん", 3, ["L", "L", "L"]),
])
def test_build_moras_uses_onset_and_rhyme(onset, rhyme, tone, expected) -> None:
    assert [m.level for m in build_moras(onset, rhyme, tone)] == expected


def test_build_moras_neutral_uses_previous_tone() -> None:
    assert [m.level for m in build_moras("ず", "い", 5, previous_tone=3)] == [
        "H",
        "H",
    ]
    assert [m.level for m in build_moras("ず", "い", 5, previous_tone=1)] == [
        "L",
        "L",
    ]


def test_build_moras_empty() -> None:
    assert build_moras("", "", 1) == ()


@pytest.mark.parametrize(("label", "word", "expected"), [
    ("桌子", (("zhuo", 1), ("zi", 5)), "/っずを'ず"),
    ("椅子", (("yi", 3), ("zi", 5)), "'い/いず"),
    ("石头", (("shi", 2), ("tou", 5)), "すい'と"),
    ("北京", (("bei", 3), ("jing", 1)), "'べ/いじん"),
    ("你好", (("ni", 2), ("hao", 3)), "にい'はお"),
    ("好人", (("hao", 3), ("ren", 2)), "'は/お/れん"),
    ("养鱼", (("yang", 3), ("yu", 2)), "'や/あ/ん/ゆう"),
    ("差不多", (("cha", 4), ("bu", 5), ("duo", 1)), "つ'あ/ぶでを"),
    ("爸爸", (("ba", 4), ("ba", 5)), "ば'あば"),
    ("大家", (("da", 4), ("jia", 1)), "だ'/あじゃあ"),
    ("良", (("liang", 2),), "'り/あん"),
    ("亮", (("liang", 4),), "/っりあ'ん"),
])
def test_render_examples(label, word, expected) -> None:
    assert render_word(word) == expected, label


def test_tsu_only_at_sentence_start() -> None:
    for yinjie in syllables():
        onset, rhyme = READINGS[yinjie]
        for tone in (1, 2, 3, 4, 5):
            for previous in (0, 1, 2, 3, 4, 5):
                groups = [build_moras(onset, rhyme, tone, previous_tone=previous)]
                out = render_run(groups)
                assert out
                if "っ" in out:
                    assert out.startswith("/っ"), (yinjie, tone, previous, out)


def test_without_accent_skips_marks() -> None:
    groups = [_test_moras("zhuo", 1, 0), _test_moras("zi", 5, 1)]
    assert render_run(groups, without_accent=True) == "ずをず"
    assert render_run(groups) == "/っずを'ず"


def test_final_low_run_uses_slash_and_final_fall_uses_apostrophe() -> None:
    # 句末三拍以上的连续低音仍靠 / 压低，不是「高 → 低」
    assert render_word((("tui", 1), ("guang", 3))) == "/ってうい'ぐ/あ/ん"
    # 句末真正的下降才用 '
    assert render_word((("shang", 4), ("ke", 4))) == "さ'あ/んけ'え"
    assert render_word((("liang", 4),)) == "/っりあ'ん"


def test_terminal_two_beat_low_run_omits_last_slash() -> None:
    # H'L/L -> H'LL：句末 H 后只有两拍低音时，末拍不再补 /
    assert render_word((("dang", 4),)) == "だ'あん"
    assert render_word((("tui", 4),)) == "て'うい"


def test_sentence_initial_two_beat_low_run_keeps_slash() -> None:
    # 句首没有 H，仍是 'L/L，不适用 H'LL 例外
    assert render_word((("hao", 3),)) == "'は/お"


def test_terminal_two_beat_low_run_keeps_slash_when_followed_by_high() -> None:
    # 不是句末：后面的高音仍需要 / 来抬高
    assert render_word((("shi", 4), ("ren", 2))) == "す'い/れん"


def test_terminal_flag_controls_two_beat_low_run() -> None:
    groups = [build_moras("だ", "あん", 4)]
    assert render_run(groups) == "だ'あん"
    assert render_run(groups, terminal=False) == "だ'あ/ん"


def test_cross_run_low_continuation_keeps_slash() -> None:
    groups = [build_moras("か", "", 3)]
    assert render_run(groups, previous_level="L") == "/か"


def test_low_runs_are_padded_everywhere() -> None:
    assert render_word((("shi", 4), ("hao", 3), ("ren", 2))) == "す'い/は/お/れん"
    assert render_word((("wo", 3), ("shi", 4), ("hao", 3), ("ren", 2))) == (
        "'う/おす'い/は/お/れん"
    )


def test_empty_run() -> None:
    assert render_run([]) == ""
    assert render_run([()]) == ""


# --- 记号 → 音高 的往返校验 -------------------------------------------------


def _tokens(rendered: str) -> list[tuple[set[str], str]]:
    """把记号串拆成 (前置记号, 假名) 序列；记号一律后附到下一拍。"""
    tokens: list[tuple[set[str], str]] = []
    marks: set[str] = set()
    for char in rendered:
        if char in "'/":
            marks.add(char)
        elif char in _SMALL and tokens and not marks:
            pre, kana = tokens[-1]
            tokens[-1] = (pre, kana + char)
        else:
            tokens.append((marks, char))
            marks = set()
    return tokens


def _simulate(rendered: str) -> list[Level]:
    """按记号语义复算每个可听拍的音高（っ 不计）。"""
    out: list[Level] = []
    phrase_pos = 0
    fallen = False
    for marks, kana in _tokens(rendered):
        is_start = "/" in marks
        if is_start:
            phrase_pos = 0
            fallen = False
        if kana == "っ":
            phrase_pos = 1
            fallen = False
            continue
        if "'" in marks:
            if out:
                out[-1] = "H"
            fallen = not is_start
            out.append("L")
            phrase_pos += 1
            continue
        if fallen or phrase_pos == 0:
            out.append("L")
        else:
            out.append("H")
        phrase_pos += 1
    return out


def assert_round_trip(groups: list[tuple[Mora, ...]]) -> None:
    """渲染后的记号必须能还原出同一串 H/L。"""
    rendered = render_run(groups)
    target = [mora.level for group in groups for mora in group]
    audible = [kana for _, kana in _tokens(rendered) if kana != "っ"]
    assert len(audible) == len(target), rendered
    assert _simulate(rendered) == target, rendered


def test_round_trip_single_syllables() -> None:
    for yinjie in syllables():
        onset, rhyme = READINGS[yinjie]
        for tone in (1, 2, 3, 4, 5):
            for previous in (0, 1, 2, 3, 4, 5):
                groups = [build_moras(onset, rhyme, tone, previous_tone=previous)]
                assert_round_trip(groups)


def test_round_trip_syllable_pairs() -> None:
    sample = ("da", "jia", "liang", "ban", "jing", "shi", "tou", "zi", "yi", "bu")
    for first in sample:
        for second in sample:
            for tone_a in (1, 2, 3, 4, 5):
                for tone_b in (1, 2, 3, 4, 5):
                    groups = [
                        _moras(first, tone_a, 0),
                        _moras(second, tone_b, tone_a),
                    ]
                    assert_round_trip(groups)
