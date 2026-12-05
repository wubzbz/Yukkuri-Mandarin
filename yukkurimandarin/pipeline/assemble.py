"""把 Document 组装成最终字符串。"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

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
    for run in doc.runs:
        if run.kind == "hanzi":
            groups = [syllable.moras for syllable in doc.run_syllables(run)]
            parts.append(render_run(groups, without_accent=without_accent))
        else:
            parts.append(convert_run(doc.run_text(run), run.kind, config))
    return doc.join(parts)
