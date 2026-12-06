"""领域对象。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PinyinEntry:
    """一个音节的读法：声部 + 韵部 + 可选的轻声短读。

    不变量：
        - ``yinjie`` 为非空音节（不含声调），如 "ni"；
        - ``onset`` / ``rhyme`` 为非空假名串；
        - ``short`` 是轻声压成一拍时的读法，可以为空（表示没有短读形）；
        - 不含声调，也不含音声记号——声调映射与记号合成固定在代码里，
          不通过数据库暴露给用户。
    """

    yinjie: str
    onset: str
    rhyme: str
    short: str = ""
