"""测试共用的显式数据：不依赖内置数据库或 READINGS。"""

from __future__ import annotations

import pytest

from yukkurimandarin import Config
from yukkurimandarin.db import PinyinEntry, PinyinRepository

#: 测试用固定音节表；与 yukkurimandarin/tablegen/readings.py 无关。
MOCK_ENTRIES = [
    PinyinEntry("ni", "に", "い"),
    PinyinEntry("hao", "は", "お"),
    PinyinEntry("shi", "す", "い"),
    PinyinEntry("jie", "じ", "え"),
    PinyinEntry("yi", "い", "い"),
    PinyinEntry("tian", "てや", "ん"),
    PinyinEntry("zhuo", "ず", "を"),
    PinyinEntry("zi", "ず", "い", "ず"),
    PinyinEntry("tou", "と", "う", "と"),
    PinyinEntry("bei", "べ", "い"),
    PinyinEntry("jing", "じ", "ん"),
    PinyinEntry("ren", "れ", "ん"),
    PinyinEntry("yang", "や", "あん"),
    PinyinEntry("yu", "ゆ", "う"),
    PinyinEntry("da", "だ", "あ"),
    PinyinEntry("jia", "じゃ", "あ"),
    PinyinEntry("cha", "つ", "あ"),
    PinyinEntry("bu", "ぶ", "う", "ぶ"),
    PinyinEntry("duo", "で", "を"),
    PinyinEntry("ma", "ま", "あ", "ま"),
    PinyinEntry("liang", "りあ", "ん"),
    PinyinEntry("ba", "ば", "あ", "ば"),
    PinyinEntry("dian", "でぃあ", "ん"),
    PinyinEntry("kong", "こ", "ん"),
    PinyinEntry("gong", "ご", "ん"),
    PinyinEntry("si", "す", "い"),
    PinyinEntry("dong", "ど", "ん"),
    PinyinEntry("xi", "し", "い"),
    PinyinEntry("di", "でぃ", "い"),
    PinyinEntry("fang", "ふぁ", "あん"),
    PinyinEntry("peng", "ぺ", "ん"),
    PinyinEntry("you", "よ", "う"),
    PinyinEntry("xiu", "しゅ", "う"),
    PinyinEntry("dou", "ど", "う"),
    PinyinEntry("fu", "ふ", "う", "ふ"),
]


@pytest.fixture
def mock_config(tmp_path) -> Config:
    """创建只含固定测试音节的可写数据库。"""
    path = tmp_path / "mock.db"
    PinyinRepository.create(path, MOCK_ENTRIES)
    return Config(database=path)
