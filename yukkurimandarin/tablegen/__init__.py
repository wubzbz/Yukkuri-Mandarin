"""默认音节表与轻声短读表。

运行时查数据库取声/韵/短读；这里的数据是内置数据库的数据源，也是规则
单测的基准。音声记号合成在 :mod:`yukkurimandarin.phonology.notation`。
"""

from __future__ import annotations

from .readings import READINGS, SHORT
from .table import fill_csv, fill_xlsx, iter_rows

__all__ = [
    "READINGS",
    "SHORT",
    "fill_csv",
    "fill_xlsx",
    "iter_rows",
]
