"""导出默认音节表（构建工具）。

这里导出的是**默认读法**，用于从零构建数据库或人工核对。
随包发行的数据库可能经过人工调整，直接整表导入会覆盖这些调整；
需要保留已有改动时，应只增量导入缺失的行。
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Iterator, Optional, Tuple, Union

from ..errors import MissingDependencyError
from ..formats import CSV_HEADERS
from .readings import READINGS, SHORT

_DEFAULT_CSV = "gr_yinjie_table.csv"
_DEFAULT_XLSX = "gr_yinjie_table.xlsx"


def iter_rows() -> Iterator[Tuple[str, str, str, str]]:
    """逐行生成 ``(音节, 声部, 韵部, 短读)``，按音节排序。"""
    for yinjie in sorted(READINGS):
        onset, rhyme = READINGS[yinjie]
        yield yinjie, onset, rhyme, SHORT.get(yinjie, "")


def fill_csv(file_path: Optional[Union[str, Path]] = None) -> int:
    """把默认音节表写入 CSV。

    Args:
        file_path: 目标路径；None 时写入当前目录的 ``gr_yinjie_table.csv``。

    Returns:
        写出的数据行数（不含表头）。
    """
    target = _resolve(file_path, _DEFAULT_CSV, ".csv")
    count = 0
    with target.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(CSV_HEADERS)
        for row in iter_rows():
            writer.writerow(row)
            count += 1
    return count


def fill_xlsx(file_path: Optional[Union[str, Path]] = None) -> int:
    """把默认音节表写入 xlsx。

    Args:
        file_path: 目标路径；None 时写入当前目录的 ``gr_yinjie_table.xlsx``。

    Returns:
        写出的数据行数（不含表头）。

    Raises:
        MissingDependencyError: 未安装 openpyxl。
    """
    openpyxl = _load_openpyxl()
    target = _resolve(file_path, _DEFAULT_XLSX, ".xlsx")
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.append(list(CSV_HEADERS))
    count = 0
    for row in iter_rows():
        sheet.append(list(row))
        count += 1
    workbook.save(target)
    return count


def _resolve(file_path: Optional[Union[str, Path]], default: str, suffix: str) -> Path:
    """确定输出路径，并补齐正确的后缀。"""
    target = Path(file_path) if file_path is not None else Path(default)
    if target.suffix.lower() != suffix:
        target = target.with_suffix(suffix)
    return target


def _load_openpyxl() -> Any:
    """导入可选的 openpyxl，缺失时给出明确异常。"""
    try:
        import openpyxl
    except ImportError as exc:
        raise MissingDependencyError(
            "未安装 openpyxl，请执行 pip install openpyxl 后再导出 xlsx。"
        ) from exc
    return openpyxl
