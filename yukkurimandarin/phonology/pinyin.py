"""拼音获取与声调 → 每拍 H/L。

本模块只依赖 pypinyin，不涉及分词、数据库或假名；
分词（jieba）由 pipeline 层负责，便于单独测试音系规则。

声调轮廓按「声部 / 韵部」两段给：

- 1 声：全 H
- 2 声：声部 L，韵部 H
- 3 声：全 L（半三声）
- 4 声：声部 H，韵部 L
- 轻声：整段 H 或整段 L，由前字原调决定

「首拍 / 其余」是错的：良 liang 的声部「りあ」是两拍，2 声应为 L L H。
"""

from __future__ import annotations

from typing import Sequence

from pypinyin import Style, pinyin

from ..mora import Level

_TONE_CHARS = frozenset("012345")

#: 四声的「(声部, 韵部)」轮廓
_CONTOURS: dict[int, tuple[Level, Level]] = {
    1: ("H", "H"),
    2: ("L", "H"),
    3: ("L", "L"),
    4: ("H", "L"),
}


def to_syllables(words: Sequence[str]) -> list[tuple[str, int]]:
    """把已分词的汉字序列转换为 (不带声调的拼音, 声调) 序列。

    Args:
        words: 已分词的汉字片段，如 ``["油库里", "普通话"]``。
            未启用分词时传入只含整段文本的单元素序列。

    Returns:
        逐字展开、与汉字总数等长的序列；声调用 1–5 表示（5 = 轻声）。

    Raises:
        ValueError: pypinyin 返回的拼音缺少声调数字（通常意味着混入了非汉字）。
    """
    entries = pinyin(list(words), style=Style.TONE3, neutral_tone_with_five=True)
    return [split_tone(entry[0]) for entry in entries]


def split_tone(pinyin: str) -> tuple[str, int]:
    """拆分带数字声调的拼音。

    Args:
        pinyin: TONE3 风格的拼音，如 ``"yi1"``、``"ma5"``。

    Returns:
        ``(不带声调的拼音, 声调)``。

    Raises:
        ValueError: pinyin 末尾不是 0–5 的声调数字。
    """
    if not pinyin or pinyin[-1] not in _TONE_CHARS:
        raise ValueError(f"拼音缺少声调数字：{pinyin!r}。")
    return pinyin[:-1], int(pinyin[-1])


def tone_levels(
    tone: int, onset: int, rhyme: int, *, neutral: Level = "L"
) -> tuple[Level, ...]:
    """返回一个音节各拍的目标音高。

    Args:
        tone: 声调，1–5；5 表示轻声。
        onset: 声部拍数。
        rhyme: 韵部拍数。
        neutral: 轻声使用的音高，仅在 tone 为 5 时生效。

    Returns:
        长度为 ``onset + rhyme`` 的 H/L 元组；拍数为 0 时返回空元组。

    Raises:
        ValueError: tone 不在 1–5。
    """
    if tone not in _CONTOURS and tone != 5:
        raise ValueError(f"声调必须是 1–5：{tone!r}。")
    if onset < 0 or rhyme < 0:
        raise ValueError("拍数不能为负。")
    beats = onset + rhyme
    if beats <= 0:
        return ()
    if tone == 5:
        return (neutral,) * beats
    head, tail = _CONTOURS[tone]
    return (head,) * onset + (tail,) * rhyme


def neutral_level(previous_tone: int) -> Level:
    """轻声的音高。

    前字上声（3）后读高，其余（含句首 0、轻声后 5）读低。

    Args:
        previous_tone: 同一句内前一个音节的**原调**；句首传 0。

    Returns:
        ``"H"`` 或 ``"L"``。
    """
    return "H" if previous_tone == 3 else "L"
