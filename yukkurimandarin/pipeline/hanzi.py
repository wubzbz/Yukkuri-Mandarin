"""汉字段处理：填拼音、按数据库填拍。

拼音与声调的获取由 phonology 包负责；本模块只做「把结果写回 Document」
以及「按音节查数据库，把声/韵展开成拍」。
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Optional

from ..mora import Mora
from ..phonology.notation import build_moras
from ..phonology.pinyin import to_syllables
from .neutral import apply_overrides

if TYPE_CHECKING:
    from jieba import Tokenizer

    from ..db.models import PinyinEntry
    from ..db.repository import PinyinRepository
    from ..segments import Document, Syllable


def fill_pinyin(doc: Document, tokenizer: Optional[Tokenizer] = None) -> Document:
    """为 Document 中的汉字填入拼音、声调与原调。

    Args:
        doc: 由 ``Document.from_text`` 生成的文档。
        tokenizer: jieba 分词器；为 None 时使用默认分词器，未安装则不分词。

    Returns:
        音节已填充的新 Document；拍仍为空。

    Raises:
        ValueError: 拼音数量与汉字数量不一致。
    """
    updated = list(doc.syllables)
    for run in doc.runs:
        if run.kind != "hanzi":
            continue
        text = doc.run_text(run)
        words = tokenizer.lcut(text) if tokenizer is not None else [text]
        pairs = to_syllables([word for word in words if word])
        if len(pairs) != run.length:
            raise ValueError(
                f"拼音数量与汉字数量不一致：{len(pairs)} != {run.length}（{text!r}）。"
            )
        pairs = apply_overrides(text, pairs)
        for offset, (syllable, tone) in enumerate(pairs):
            index = run.syl_start + offset
            updated[index] = replace(
                updated[index], syllable=syllable, tone=tone, base_tone=tone
            )
    return doc.with_syllables(updated)


def fill_moras(doc: Document, repository: PinyinRepository) -> Document:
    """查询数据库，为每个音节填入拍（假名 + 音高）。

    所有音节的查询合并为一次批量请求，避免逐字查库。

    Args:
        doc: 已完成拼音与变调的文档。
        repository: 拼音数据库仓储。

    Returns:
        拍已填充的新 Document；数据库里没有的音节留空。
    """
    updated = list(doc.syllables)
    keys: list[str] = []
    positions: list[int] = []
    previous: list[int] = []
    for run in doc.runs:
        if run.kind != "hanzi":
            continue
        for index in range(run.syl_start, run.syl_end):
            keys.append(updated[index].syllable)
            positions.append(index)
            previous.append(
                updated[index - 1].base_tone if index > run.syl_start else 0
            )

    entries = repository.get_many(keys)
    if len(entries) != len(keys):
        raise ValueError(
            f"批量查询结果数量不一致：{len(entries)} != {len(keys)}。"
        )
    for position, prev_tone, entry in zip(positions, previous, entries):
        moras = _moras_for(updated[position], entry, prev_tone)
        if updated[position].moras != moras:
            updated[position] = replace(updated[position], moras=moras)
    return doc.with_syllables(updated)


def _moras_for(
    syllable: Syllable, entry: Optional[PinyinEntry], previous_tone: int
) -> tuple[Mora, ...]:
    """把一个音节的数据库读法展开成拍。"""
    if entry is None:
        return ()
    tone = syllable.tone
    if tone == 5 and entry.short:
        return build_moras("", entry.short, tone, previous_tone=previous_tone)
    return build_moras(
        entry.onset, entry.rhyme, tone, previous_tone=previous_tone
    )
