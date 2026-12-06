"""把 Document 组装成最终字符串。"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from ..mora import Level
from ..phonology.notation import render_run
from .non_hanzi import convert_run

if TYPE_CHECKING:
    from ..segments import Document
    from ..settings import NonHanziModes


def assemble(
    doc: Document,
    config: Optional[NonHanziModes] = None,
    *,
    without_accent: bool = False,
) -> str:
    """按片段顺序拼装输出。

    汉字段按句切渲染：音高与记号在一次遍历里算好；``without_accent``
    直接跳过记号步骤，不做任何后处理。非汉字段交给
    :mod:`pipeline.non_hanzi` 处理。

    Args:
        doc: 已完成拼音、变调与填拍的文档。
        config: 非汉字处理模式；为 None 时使用默认配置。
        without_accent: 是否跳过音声记号。

    Returns:
        拼装后的文本。
    """
    parts = []
    previous_level: Optional[Level] = None
    converted = [
        "" if run.kind == "hanzi"
        else convert_run(doc.run_text(run), run.kind, config)
        for run in doc.runs
    ]
    terminal_flags = _terminal_flags(doc, converted)
    for index, run in enumerate(doc.runs):
        if run.kind == "hanzi":
            groups = [syllable.moras for syllable in doc.run_syllables(run)]
            parts.append(
                render_run(
                    groups,
                    without_accent=without_accent,
                    previous_level=previous_level,
                    terminal=terminal_flags[index],
                )
            )
            moras = [mora for group in groups for mora in group]
            previous_level = moras[-1].level if moras else None
        else:
            text = converted[index]
            parts.append(text)
            if text:
                # 保留下来的非汉字（标点、假名、英文等）会打断音高链
                previous_level = None
    return doc.join(parts)


def _terminal_flags(doc: "Document", converted: list[str]) -> list[bool]:
    """标记每个汉字段之后是否就是句末（没有继续的低音段）。"""
    flags = [False] * len(doc.runs)
    continues = False
    for index in range(len(doc.runs) - 1, -1, -1):
        if doc.runs[index].kind == "hanzi":
            flags[index] = not continues
            continues = True
        elif converted[index]:
            # 保留下来的非汉字会重置音高链，后面的汉字段不再与前面连续
            continues = False
    return flags
