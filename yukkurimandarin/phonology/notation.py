"""音声记号合成：把每拍 H/L 翻译成 ``'``、``/``、``っ``。

记号语义：

- ``'`` 标记「高 → 低」，比 ``/`` 更强；句末的下降也只能写 ``H'L``；
- ``/`` 只在**后面要抬高**或**连续低音要压住**时使用；
- 句末低音段只有两拍、且前一拍为 H 时，末拍不再补 ``/``：``H'L/L`` 写作 ``H'LL``；
- ``っ`` 是占位的无声拍，只在句首让真正的前两拍都落在高音上；
- 句首低音段和句中低音段一样，除第一拍外每拍都补 ``/``。
"""

from __future__ import annotations

from typing import Optional, Sequence

from ..mora import Level, Mora, split_morae
from .pinyin import neutral_level, tone_levels


def build_moras(
    onset: str, rhyme: str, tone: int, *, previous_tone: int = 0
) -> tuple[Mora, ...]:
    """把（声部, 韵部, 声调）展开成「拍 + 音高」。

    Args:
        onset: 声部假名串。
        rhyme: 韵部假名串。
        tone: 变调后的声调，1–5。
        previous_tone: 同一句内前一个音节的**原调**，只用于轻声定性；
            句首或片段开头传 0。

    Returns:
        拍序列；声韵都为空时返回空元组。
    """
    onset_morae = split_morae(onset)
    rhyme_morae = split_morae(rhyme)
    if not onset_morae and not rhyme_morae:
        return ()
    if tone == 5:
        levels = tone_levels(
            tone,
            len(onset_morae),
            len(rhyme_morae),
            neutral=neutral_level(previous_tone),
        )
    else:
        levels = tone_levels(tone, len(onset_morae), len(rhyme_morae))
    return tuple(
        Mora(kana, level) for kana, level in zip(onset_morae + rhyme_morae, levels)
    )


def render_run(
    groups: Sequence[Sequence[Mora]],
    *,
    without_accent: bool = False,
    previous_level: Optional[Level] = None,
    terminal: bool = True,
) -> str:
    """渲染一个连续汉字片段（句切之内）的全部拍。

    Args:
        groups: 逐音节的拍序列，按发音顺序排列。
        without_accent: 为 True 时跳过记号步骤，只拼假名。
        previous_level: 紧邻的上一个输出拍的音高。为 None 表示句首（或前面
            有标点/停顿）；非 None 时表示这个片段与上一段低音/高音相连，
            不应再套用句首规则。
        terminal: 这个片段是否就是句末。只有句末才省略两拍低音段末拍的
            ``/``；后面还有连续的低音段时仍需保留。

    Returns:
        带音声记号的字符串；without_accent 时只含假名。
    """
    moras = [mora for group in groups for mora in group]
    if not moras:
        return ""
    if without_accent:
        return "".join(mora.kana for mora in moras)
    return _render_accented(moras, previous_level, terminal)


def _render_accented(
    moras: Sequence[Mora],
    previous_level: Optional[Level] = None,
    terminal: bool = True,
) -> str:
    """按拍逐个加前缀记号。"""
    levels: list[Level] = [mora.level for mora in moras]
    offset = 0
    if previous_level is not None:
        # 前面还有拍：把上一拍当作相邻低音/高音，而不是句首
        levels = [previous_level, *levels]
        offset = 1
    count = len(levels)
    # 句中升调：把 / 放在上升前的最后一个低音拍上
    starts = {
        index
        for index in range(1, count - 1)
        if levels[index] == "L" and levels[index + 1] == "H"
    }
    starts |= _low_run_breaks(levels, offset, terminal)
    parts: list[str] = []
    for index, mora in enumerate(moras):
        parts.append(_prefix(levels, index + offset, starts) + mora.kana)
    return "".join(parts)


def _low_run_breaks(
    levels: Sequence[Level], offset: int = 0, terminal: bool = True
) -> set[int]:
    """连续低音段：除第一拍外，每拍都补 ``/`` 压住。

    句末低音段只有两拍、且前一拍为 H 时，末拍不再补 ``/``，写成 ``H'LL``
    而不是 ``H'L/L``。句首的 ``'L/L``、从上一段延续过来的低音段，以及
    ``terminal=False`` 的情况都保留 ``/``。
    """
    breaks: set[int] = set()
    index = 0
    while index < len(levels):
        if levels[index] != "L":
            index += 1
            continue
        end = index
        while end < len(levels) and levels[end] == "L":
            end += 1
        breaks |= set(range(index + 1, end))
        if (
            terminal
            and end == len(levels)
            and end - index == 2
            and index >= offset
            and index > 0
            and levels[index - 1] == "H"
        ):
            breaks.discard(end - 1)
        index = end
    return breaks


def _prefix(levels: Sequence[Level], index: int, starts: set[int]) -> str:
    """返回第 index 拍的前缀记号。"""
    if index == 0:
        if levels[0] == "H":
            # 句首就是高音：第二拍也高时，用っ吃掉默认的低音拍
            return "" if len(levels) > 1 and levels[1] == "L" else "/っ"
        # 句首是不稳定点：第二拍也低时，必须用 ' 压住（LLH → 'L/LH）
        if len(levels) == 1 or levels[1] == "L":
            return "'"
        return ""
    rising = index in starts
    falling = levels[index - 1] == "H" and levels[index] == "L"
    if rising and falling:
        # 同一点既下降又抬高：先 ' 再 /，' 更强
        return "'/"
    if rising:
        return "/"
    if falling:
        return "'"
    return ""
