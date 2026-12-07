"""按节日自动切换 README 封面图。

封面素材在 ``docs/Asset/cover/``：

======  ===========================  ==============================
变体    区间                          说明
======  ===========================  ==============================
1       农历腊月廿三 ~ 正月十五        小年 ~ 元宵（春节档）
2       农历八月初一 ~ 八月十八        中秋档
3       公历 10 月 15 日 ~ 11 月 15 日  秋季节日档
4       公历 12 月 1 日 ~ 12 月 31 日   年末档
======  ===========================  ==============================

区间之外显示默认封面 ``YM-new-main.png``。README 引用的是
``YM-new-current.png``，它由本脚本（或 CI 定时任务）覆盖写入，默认封面
本身永远不会被改动，因此随时可以回退。

用法::

    python tools/seasonal_cover.py                        # 今天该显示哪张
    python tools/seasonal_cover.py --date 2026-02-17      # 指定日期
    python tools/seasonal_cover.py --apply                # 写入 current 文件
    python tools/seasonal_cover.py --apply --github-output  # CI 用

``--apply`` 是幂等的：目标图与 current 图字节相同则不会改动文件，
``--github-output`` 会把 ``variant`` / ``label`` / ``changed`` / ``date`` /
``path`` 写入 ``$GITHUB_OUTPUT``。
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import os
import sys
from pathlib import Path
from typing import List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
COVER_DIR = ROOT / "docs" / "Asset" / "cover"
DEFAULT_COVER = COVER_DIR / "YM-new-main.png"
CURRENT_COVER = COVER_DIR / "YM-new-current.png"

#: 农历春节档：腊月廿三（北方小年）当天开始，正月十五（元宵）当天结束
SPRING_START = (12, 23)
SPRING_END = (1, 15)
#: 农历中秋档：八月初一 ~ 八月十八
MID_AUTUMN_START = (8, 1)
MID_AUTUMN_END = (8, 18)
#: 公历秋季档：10 月 15 日 ~ 11 月 15 日
AUTUMN_START = (10, 15)
AUTUMN_END = (11, 15)
#: 公历年末档：12 月 1 日 ~ 12 月 31 日
YEAR_END_START = (12, 1)
YEAR_END_END = (12, 31)

#: 变体编号 -> 文件名
VARIANTS = {
    1: "YM-new-1.png",
    2: "YM-new-2.png",
    3: "YM-new-3.png",
    4: "YM-new-4.png",
}

# 农历数据表：1901–2100 年，每年一个整数。
#
# 位布局（沿用通用农历数据结构）：
#   - bit 0–3      闰月月份，0 表示无闰月
#   - bit 16       该闰月为 30 天（为 0 则 29 天）
#   - bit (16 - m) 第 m 个农历月为 30 天（为 0 则 29 天），m = 1..12
#
# 数据由 .NET ChineseLunisolarCalendar 逐日导出后校验：1901-02-19 ~
# 2100-12-31 共 2473 个月初、198 个农历年长度全部吻合。改动此表前请先
# 跑 tests/test_seasonal_cover.py，其中固定了若干已知的春节与中秋日期。
_LUNAR_INFO: List[int] = [
    0x04AE0, 0x0A570, 0x054D5, 0x0D260, 0x0D950, 0x16554, 0x056A0, 0x09AD0,
    0x055D2, 0x04AE0, 0x0A5B6, 0x0A4D0, 0x0D250, 0x1D255, 0x0B540, 0x0D6A0,
    0x0ADA2, 0x095B0, 0x14977, 0x04970, 0x0A4B0, 0x0B4B5, 0x06A50, 0x06D40,
    0x1AB54, 0x02B60, 0x09570, 0x052F2, 0x04970, 0x06566, 0x0D4A0, 0x0EA50,
    0x16A95, 0x05AD0, 0x02B60, 0x186E3, 0x092E0, 0x1C8D7, 0x0C950, 0x0D4A0,
    0x1D8A6, 0x0B550, 0x056A0, 0x1A5B4, 0x025D0, 0x092D0, 0x0D2B2, 0x0A950,
    0x0B557, 0x06CA0, 0x0B550, 0x15355, 0x04DA0, 0x0A5B0, 0x14573, 0x052B0,
    0x0A9A8, 0x0E950, 0x06AA0, 0x0AEA6, 0x0AB50, 0x04B60, 0x0AAE4, 0x0A570,
    0x05260, 0x0F263, 0x0D950, 0x05B57, 0x056A0, 0x096D0, 0x04DD5, 0x04AD0,
    0x0A4D0, 0x0D4D4, 0x0D250, 0x0D558, 0x0B540, 0x0B6A0, 0x195A6, 0x095B0,
    0x049B0, 0x0A974, 0x0A4B0, 0x0B27A, 0x06A50, 0x06D40, 0x0AF46, 0x0AB60,
    0x09570, 0x04AF5, 0x04970, 0x064B0, 0x074A3, 0x0EA50, 0x06B58, 0x05AC0,
    0x0AB60, 0x096D5, 0x092E0, 0x0C960, 0x0D954, 0x0D4A0, 0x0DA50, 0x07552,
    0x056A0, 0x0ABB7, 0x025D0, 0x092D0, 0x0CAB5, 0x0A950, 0x0B4A0, 0x0BAA4,
    0x0AD50, 0x055D9, 0x04BA0, 0x0A5B0, 0x15176, 0x052B0, 0x0A930, 0x07954,
    0x06AA0, 0x0AD50, 0x05B52, 0x04B60, 0x0A6E6, 0x0A4E0, 0x0D260, 0x0EA65,
    0x0D530, 0x05AA0, 0x076A3, 0x096D0, 0x04AFB, 0x04AD0, 0x0A4D0, 0x1D0B6,
    0x0D250, 0x0D520, 0x0DD45, 0x0B5A0, 0x056D0, 0x055B2, 0x049B0, 0x0A577,
    0x0A4B0, 0x0AA50, 0x1B255, 0x06D20, 0x0ADA0, 0x14B63, 0x09370, 0x049F8,
    0x04970, 0x064B0, 0x168A6, 0x0EA50, 0x06B20, 0x1A6C4, 0x0AAE0, 0x092E0,
    0x0D2E3, 0x0C960, 0x0D557, 0x0D4A0, 0x0DA50, 0x05D55, 0x056A0, 0x0A6D0,
    0x055D4, 0x052D0, 0x0A9B8, 0x0A950, 0x0B4A0, 0x0B6A6, 0x0AD50, 0x055A0,
    0x0ABA4, 0x0A5B0, 0x052B0, 0x0B273, 0x06930, 0x07337, 0x06AA0, 0x0AD50,
    0x14B55, 0x04B60, 0x0A570, 0x054E4, 0x0D260, 0x0E968, 0x0D520, 0x0DAA0,
    0x16AA6, 0x056D0, 0x04AE0, 0x0A9D4, 0x0A4D0, 0x0D150, 0x0F252, 0x0D530,
]

#: 农历 1901 年正月初一（表格起点）
_EPOCH = dt.date(1901, 2, 19)
#: 表格终点；2100 年腊月长度由 2100 年内日期反推，超出该日不做换算
_LAST_DATE = dt.date(2100, 12, 31)
FIRST_YEAR = 1901
LAST_YEAR = 2100

_CHINA_TZ = dt.timezone(dt.timedelta(hours=8))
_MONTH_NAMES = ["正", "二", "三", "四", "五", "六", "七", "八", "九", "十", "冬", "腊"]
_DAY_NAMES = [
    "初一", "初二", "初三", "初四", "初五", "初六", "初七", "初八", "初九", "初十",
    "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八", "十九", "二十",
    "廿一", "廿二", "廿三", "廿四", "廿五", "廿六", "廿七", "廿八", "廿九", "三十",
]


class LunarRangeError(ValueError):
    """日期超出内置农历表范围。"""


def year_days(year: int) -> int:
    """返回农历某年的总天数（354 ~ 385）。"""
    info = _LUNAR_INFO[year - FIRST_YEAR]
    days = 29 * 12
    for month in range(1, 13):
        if info & (1 << (16 - month)):
            days += 1
    leap = info & 0xF
    if leap:
        days += 30 if info & 0x10000 else 29
    return days


def lunar_date(day: dt.date) -> Tuple[int, int, int]:
    """把公历日期换算成农历 (年, 月, 日)。

    闰月以负数月份表示，例如 2025 年闰六月初一返回 ``(2025, -6, 1)``。

    Args:
        day: 公历日期。

    Returns:
        (农历年, 农历月, 农历日)。

    Raises:
        LunarRangeError: 日期超出 1901-02-19 ~ 2100-12-31。
    """
    offset = (day - _EPOCH).days
    if offset < 0:
        raise LunarRangeError(f"{day} 早于农历表起点 1901-02-19")
    if day > _LAST_DATE:
        raise LunarRangeError(f"{day} 晚于农历表终点 2100-12-31")
    year = FIRST_YEAR
    while offset >= year_days(year):
        offset -= year_days(year)
        year += 1
        if year > LAST_YEAR:
            raise LunarRangeError(f"{day} 晚于农历表终点 2100-12-31")
    info = _LUNAR_INFO[year - FIRST_YEAR]
    leap = info & 0xF
    leap_days = 30 if info & 0x10000 else 29
    month = 1
    while month <= 12:
        length = 30 if info & (1 << (16 - month)) else 29
        if offset < length:
            return year, month, offset + 1
        offset -= length
        if leap and month == leap:
            if offset < leap_days:
                return year, -month, offset + 1
            offset -= leap_days
        month += 1
    raise AssertionError(f"农历表数据异常：{day}")


def format_lunar(day: dt.date) -> str:
    """把公历日期格式化成中文农历，例如 ``农历2026年腊月廿三``。"""
    year, month, lunar_day = lunar_date(day)
    leap = "闰" if month < 0 else ""
    name = _MONTH_NAMES[abs(month) - 1]
    return f"农历{year}年{leap}{name}月{_DAY_NAMES[lunar_day - 1]}"


def _in_spring(lunar: Tuple[int, int, int]) -> bool:
    _, month, lunar_day = lunar
    if month == SPRING_START[0] and lunar_day >= SPRING_START[1]:
        return True
    return month == SPRING_END[0] and lunar_day <= SPRING_END[1]


def _in_mid_autumn(lunar: Tuple[int, int, int]) -> bool:
    _, month, lunar_day = lunar
    return month == MID_AUTUMN_START[0] and MID_AUTUMN_START[1] <= lunar_day <= MID_AUTUMN_END[1]


def matching_variants(day: dt.date) -> List[int]:
    """返回该日期命中的所有变体编号（正常情况至多一个）。"""
    lunar = lunar_date(day)
    found: List[int] = []
    if _in_spring(lunar):
        found.append(1)
    if _in_mid_autumn(lunar):
        found.append(2)
    md = (day.month, day.day)
    if AUTUMN_START <= md <= AUTUMN_END:
        found.append(3)
    if YEAR_END_START <= md <= YEAR_END_END:
        found.append(4)
    return found


def season_variant(day: dt.date) -> Optional[int]:
    """返回该日期应使用的封面变体编号；不在任何区间内返回 ``None``。"""
    found = matching_variants(day)
    if not found:
        return None
    if len(found) > 1:
        raise AssertionError(f"{day} 同时命中多个封面变体：{found}")
    return found[0]


def cover_path(variant: Optional[int]) -> Path:
    """变体编号对应的图片路径，``None`` 表示默认封面。"""
    if variant is None:
        return DEFAULT_COVER
    return COVER_DIR / VARIANTS[variant]


def china_today() -> dt.date:
    """返回中国时区（UTC+8）的今天。"""
    return dt.datetime.now(_CHINA_TZ).date()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def apply_cover(day: dt.date, current: Path = CURRENT_COVER) -> Tuple[Optional[int], bool]:
    """把该日期对应的封面写入 ``current``（默认 ``YM-new-current.png``）。

    返回 ``(变体编号, 是否改动)``。内容一致时不写文件，便于 CI 判断是否需要提交。

    Args:
        day: 公历日期。
        current: 目标文件，默认 README 引用的 ``YM-new-current.png``。
    """
    variant = season_variant(day)
    target = cover_path(variant)
    if not target.is_file():
        raise FileNotFoundError(f"缺少封面素材：{target}")
    if current.is_file() and _sha256(current) == _sha256(target):
        return variant, False
    current.write_bytes(target.read_bytes())
    return variant, True


def _write_github_output(variant: Optional[int], changed: bool, day: dt.date) -> None:
    output = os.environ.get("GITHUB_OUTPUT")
    if not output:
        return
    label = f"变体 {variant}" if variant else "默认封面"
    with open(output, "a", encoding="utf-8") as fh:
        fh.write(f"variant={variant or 'default'}\n")
        fh.write(f"label={label}\n")
        fh.write(f"changed={'true' if changed else 'false'}\n")
        fh.write(f"date={day.isoformat()}\n")
        fh.write(f"path={cover_path(variant).relative_to(ROOT).as_posix()}\n")


def _parse_date(text: str) -> dt.date:
    try:
        return dt.date.fromisoformat(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"日期格式应为 YYYY-MM-DD：{text}") from exc


def main(argv: Optional[List[str]] = None) -> int:
    """命令行入口，返回进程退出码。"""
    parser = argparse.ArgumentParser(description="按节日切换 README 封面（变体 1–4）。")
    parser.add_argument("--date", type=_parse_date, help="计算指定日期，默认中国时区的今天")
    parser.add_argument("--apply", action="store_true", help="把结果写入 YM-new-current.png")
    parser.add_argument("--github-output", action="store_true", help="向 $GITHUB_OUTPUT 写出 variant/label/changed")
    args = parser.parse_args(argv)

    day = args.date or china_today()
    try:
        variant = season_variant(day)
    except LunarRangeError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2

    lunar_text = format_lunar(day)
    label = f"变体 {variant}" if variant else "默认封面"
    if not args.apply:
        print(f"{day}（{lunar_text}）→ {label}：{cover_path(variant).name}")
        if args.github_output:
            _write_github_output(variant, False, day)
        return 0

    variant, changed = apply_cover(day, CURRENT_COVER)
    state = "已更新" if changed else "无变化"
    print(f"{day}（{lunar_text}）→ {label}，{state}：{cover_path(variant).name}")
    if args.github_output:
        _write_github_output(variant, changed, day)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
