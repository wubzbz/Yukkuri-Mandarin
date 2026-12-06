"""拍（モーラ）与音高等级。

一拍是音声记号能插入的最小单位：拗音「びゃ」算一拍；长音的每个假名各占一拍
（「ばあ」是 ば + あ 两拍）；拨音「ん」自成一拍。

`Level` 只有 H（高） / L（低） 两档。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

#: 目标音高
Level = Literal["H", "L"]

#: 小写假名：并入前一拍；「っ」「ん」不在此列，它们各自成拍
#: 只支持平假名——AquesTalk 的音声记号不接受片假名。
_SMALL = frozenset("ゃゅょぁぃぅぇぉゎ")


@dataclass(frozen=True)
class Mora:
    """一拍：表层假名 + 目标音高。"""

    kana: str
    level: Level


def split_morae(text: str) -> tuple[str, ...]:
    """把假名串按拍切开。

    Args:
        text: 不含音声记号的假名串，如 ``"じいん"``、``"びゃお"``。

    Returns:
        逐拍的元组；小写假名并入前一拍，``っ`` / ``ん`` 各自成拍。
    """
    morae: list[str] = []
    for char in text:
        if char in _SMALL and morae:
            morae[-1] += char
        else:
            morae.append(char)
    return tuple(morae)
