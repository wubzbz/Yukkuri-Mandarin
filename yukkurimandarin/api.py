"""公共 API：把输入文本转换为假名拟音。

`Converter` 持有运行时资源（数据库连接、分词器），适合批量转换；
顶层 `text_convert` / `pinyin_convert` 是单次调用的便捷入口。
"""

from __future__ import annotations

import logging
import threading
from typing import TYPE_CHECKING, List, Optional, Sequence, Tuple

from .db import PinyinRepository
from .mora import Mora
from .phonology.notation import build_moras, render_run
from .phonology.sandhi import apply as apply_sandhi
from .pipeline import assemble, fill_moras, fill_pinyin, normalize_text
from .segments import Document
from .settings import DEFAULT_CONFIG, Config

if TYPE_CHECKING:
    from jieba import Tokenizer

# 拼音输入里的 ASCII 标点 → 输出标点
_PUNCTUATION = {",": "、", ".": "。", ";": ",", "?": "?"}


class Converter:
    """持有配置与运行时资源的转换器。

    数据库连接与分词器都是懒加载的；用一个实例连续转换多条文本时，
    连接只会打开一次。实例不是线程安全的，每个线程应各用一个。
    """

    def __init__(
        self,
        config: Config = DEFAULT_CONFIG,
        tokenizer: Optional["Tokenizer"] = None,
    ) -> None:
        """构造转换器。

        Args:
            config: 转换配置。
            tokenizer: jieba 分词器；None 时在首次转换时创建默认分词器。
        """
        self._config = config
        self._tokenizer = tokenizer
        self._tokenizer_ready = tokenizer is not None
        self._repository: Optional[PinyinRepository] = None

    @property
    def config(self) -> Config:
        """当前配置。"""
        return self._config

    @property
    def tokenizer(self) -> Optional["Tokenizer"]:
        """分词器；未安装 jieba 时为 None。"""
        if not self._tokenizer_ready:
            self._tokenizer = _default_tokenizer()
            self._tokenizer_ready = True
        return self._tokenizer

    @property
    def repository(self) -> PinyinRepository:
        """拼音数据库仓储；首次访问时打开。

        内置库始终只读；自定义库也优先只读打开。旧版（schema v2 及更早）数据库
        不再支持，会直接抛出 ``SchemaError``。
        """
        if self._repository is None:
            path = self._config.database
            if path is None:
                self._repository = PinyinRepository.open()
            else:
                self._repository = PinyinRepository.open(path, readonly=True)
        return self._repository

    def close(self) -> None:
        """关闭数据库连接；可重复调用。"""
        if self._repository is not None:
            self._repository.close()
            self._repository = None

    def __enter__(self) -> "Converter":
        return self

    def __exit__(self, exc_type: object, exc_value: object, traceback: object) -> None:
        self.close()

    def text_convert(self, sentence: str, *, without_accent: bool = False) -> str:
        """将中文句子转换为伪日本语。

        Args:
            sentence: 输入的句子。
            without_accent: 是否跳过音声记号（只输出假名）。

        Returns:
            转换后的句子。

        Raises:
            ValueError: sentence 不是字符串。
        """
        _check_sentence(sentence)
        if not sentence:
            return ""
        document = Document.from_text(normalize_text(sentence))
        # 没有汉字段时不碰分词器和数据库
        if any(run.kind == "hanzi" for run in document.runs):
            document = fill_pinyin(document, self.tokenizer)
            document = apply_sandhi(document)
            document = fill_moras(document, self.repository)
        return assemble(
            document,
            self._config.non_hanzi,
            without_accent=without_accent,
        )

    def pinyin_convert(
        self,
        sentence: str,
        *,
        error: str = "",
        without_accent: bool = False,
    ) -> str:
        """将拼音序列转换为伪日本语。

        Args:
            sentence: 以空格分隔的拼音，音节末尾带 0–5 的声调数字
                （0 视作轻声）。
            error: 查询无结果时的返回值；传 ``"keep"`` 时保留原音节。
            without_accent: 是否跳过音声记号（只输出假名）。

        Returns:
            转换后的句子。

        Raises:
            ValueError: sentence 不是字符串。
        """
        _check_sentence(sentence)
        if not sentence:
            return ""
        parts: List[str] = []
        run: List[Tuple[str, int]] = []
        for syllable, tone in _parse_pinyin_tokens(sentence):
            if tone == 0:
                parts.append(
                    _render_pinyin_run(run, self.repository, error, without_accent)
                )
                run = []
                fallback = syllable if error == "keep" else error
                parts.append(_PUNCTUATION.get(syllable, fallback))
            else:
                run.append((syllable, tone))
        parts.append(_render_pinyin_run(run, self.repository, error, without_accent))
        return "".join(parts)


def _render_pinyin_run(
    tokens: Sequence[Tuple[str, int]],
    repository: PinyinRepository,
    error: str,
    without_accent: bool,
) -> str:
    """渲染一个句切内的拼音 token；查不到的音节会切断句切。"""
    if not tokens:
        return ""
    entries = repository.get_many([syllable for syllable, _ in tokens])
    if len(entries) != len(tokens):
        raise ValueError(
            f"批量查询结果数量不一致：{len(entries)} != {len(tokens)}。"
        )
    groups: List[Tuple[Mora, ...]] = []
    parts: List[str] = []
    previous = 0
    previous_level = None

    def flush() -> None:
        nonlocal groups, previous, previous_level
        if groups:
            parts.append(
                render_run(
                    groups,
                    without_accent=without_accent,
                    previous_level=previous_level,
                )
            )
            moras = [mora for group in groups for mora in group]
            previous_level = moras[-1].level if moras else None
        groups = []
        previous = 0

    for (syllable, tone), entry in zip(tokens, entries):
        if entry is None:
            flush()
            parts.append(syllable if error == "keep" else error)
            previous_level = None
            continue
        short = entry.short if tone == 5 else ""
        if short:
            groups.append(build_moras("", short, tone, previous_tone=previous))
        else:
            groups.append(
                build_moras(
                    entry.onset, entry.rhyme, tone, previous_tone=previous
                )
            )
        previous = tone
    flush()
    return "".join(parts)


def text_convert(
    sentence: str,
    *,
    without_accent: bool = False,
    config: Config = DEFAULT_CONFIG,
    tokenizer: Optional["Tokenizer"] = None,
) -> str:
    """单次转换的便捷入口，等价于临时创建一个 Converter。

    Args:
        sentence: 输入的句子。
        without_accent: 是否跳过音声记号（只输出假名）。
        config: 转换配置。
        tokenizer: jieba 分词器；None 时使用默认分词器。

    Returns:
        转换后的句子。
    """
    with Converter(config, tokenizer) as converter:
        return converter.text_convert(sentence, without_accent=without_accent)


def pinyin_convert(
    sentence: str,
    *,
    error: str = "",
    without_accent: bool = False,
    config: Config = DEFAULT_CONFIG,
) -> str:
    """单次拼音转换的便捷入口，等价于临时创建一个 Converter。

    Args:
        sentence: 以空格分隔的拼音。
        error: 查询无结果时的返回值。
        without_accent: 是否跳过音声记号（只输出假名）。
        config: 转换配置。

    Returns:
        转换后的句子。
    """
    with Converter(config) as converter:
        return converter.pinyin_convert(
            sentence, error=error, without_accent=without_accent
        )


def _parse_pinyin_tokens(sentence: str) -> List[Tuple[str, int]]:
    """把拼音输入拆成 (音节, 声调)；无调数字的片段视为标点（声调 0）。"""
    tokens: List[Tuple[str, int]] = []
    for token in sentence.split():
        if token and token[-1] in "012345":
            tone = int(token[-1])
            # 输入里的 0 视作轻声 5；真正的标点 token 没有声调数字
            tokens.append((token[:-1], 5 if tone == 0 else tone))
        else:
            tokens.append((token, 0))
    return tokens


# 默认分词器进程内共享；jieba 首次分词要加载词典，不能每个 Converter 建一个
_TOKENIZER_LOCK = threading.Lock()
_DEFAULT_TOKENIZER: Optional["Tokenizer"] = None
_TOKENIZER_INITIALIZED = False


def _default_tokenizer() -> Optional["Tokenizer"]:
    """返回进程内共享的默认分词器；未安装 jieba 时返回 None。"""
    global _DEFAULT_TOKENIZER, _TOKENIZER_INITIALIZED
    if _TOKENIZER_INITIALIZED:
        return _DEFAULT_TOKENIZER
    with _TOKENIZER_LOCK:
        if not _TOKENIZER_INITIALIZED:
            _DEFAULT_TOKENIZER = _create_tokenizer()
            _TOKENIZER_INITIALIZED = True
    return _DEFAULT_TOKENIZER


def _create_tokenizer() -> Optional["Tokenizer"]:
    """创建分词器；未安装 jieba 时返回 None。"""
    try:
        import jieba
        from jieba import Tokenizer
    except ImportError:
        return None
    # 默认分词器加载词典时会输出 INFO 级日志，这里压到 WARNING
    jieba.setLogLevel(logging.WARNING)
    return Tokenizer()


def _check_sentence(sentence: str) -> None:
    """校验输入类型。"""
    if not isinstance(sentence, str):
        raise ValueError(f"参数sentence必须是字符串: {sentence}")
