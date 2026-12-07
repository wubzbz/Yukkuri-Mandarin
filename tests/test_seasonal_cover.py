"""测试封面季节切换：农历换算、区间边界与幂等写入。"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pytest

from tools import seasonal_cover as sc

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("2024-02-10", (2024, 1, 1)),
        ("2025-01-29", (2025, 1, 1)),
        ("2026-02-17", (2026, 1, 1)),
        ("2026-09-25", (2026, 8, 15)),
        ("2025-10-06", (2025, 8, 15)),
        ("2024-09-17", (2024, 8, 15)),
        ("2026-12-07", (2026, 10, 29)),
        ("1901-02-19", (1901, 1, 1)),
    ],
)
def test_lunar_date_known_days(text: str, expected: tuple) -> None:
    assert sc.lunar_date(dt.date.fromisoformat(text)) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("2025-07-25", (2025, -6, 1)),  # 闰六月初一
        ("2025-07-01", (2025, 6, 7)),
        ("2023-03-22", (2023, -2, 1)),  # 闰二月初一
        ("2033-12-22", (2033, -11, 1)),  # 2033 年闰十一月
    ],
)
def test_lunar_date_leap_months(text: str, expected: tuple) -> None:
    assert sc.lunar_date(dt.date.fromisoformat(text)) == expected


@pytest.mark.parametrize(
    ("text", "variant"),
    [
        ("2026-02-09", None),  # 腊月廿二
        ("2026-02-10", 1),  # 腊月廿三，小年
        ("2026-02-17", 1),  # 正月初一
        ("2026-03-03", 1),  # 正月十五，元宵
        ("2026-03-04", None),  # 正月十六
        ("2026-09-10", None),  # 七月廿九
        ("2026-09-11", 2),  # 八月初一
        ("2026-09-28", 2),  # 八月十八
        ("2026-09-29", None),  # 八月十九
        ("2026-10-14", None),
        ("2026-10-15", 3),
        ("2026-11-15", 3),
        ("2026-11-16", None),
        ("2026-11-30", None),
        ("2026-12-01", 4),
        ("2026-12-31", 4),
        ("2027-01-01", None),
    ],
)
def test_season_variant_boundaries(text: str, variant: int | None) -> None:
    assert sc.season_variant(dt.date.fromisoformat(text)) == variant


def test_no_date_matches_two_ranges() -> None:
    """1901–2100 的每一天最多命中一个区间。"""
    day = dt.date(1901, 2, 19)
    end = dt.date(2100, 12, 1)
    while day < end:
        found = sc.matching_variants(day)
        assert len(found) <= 1, f"{day} 命中 {found}"
        day += dt.timedelta(days=1)


def test_mid_autumn_never_reaches_autumn_range() -> None:
    """八月十八最晚也早于 10 月 15 日。"""
    latest = dt.date.min
    day = dt.date(1901, 2, 19)
    while day < dt.date(2100, 12, 1):
        lunar = sc.lunar_date(day)
        if lunar[1] == 8 and lunar[2] == 18:
            latest = day
        day += dt.timedelta(days=1)
    assert latest != dt.date.min
    assert (latest.month, latest.day) < (10, 15)


def test_lunar_range_error() -> None:
    with pytest.raises(sc.LunarRangeError):
        sc.lunar_date(dt.date(1901, 1, 1))
    with pytest.raises(sc.LunarRangeError):
        sc.lunar_date(dt.date(2101, 1, 1))


def test_cover_files_exist() -> None:
    for name in ["YM-new-main.png"] + list(sc.VARIANTS.values()):
        assert (sc.COVER_DIR / name).is_file(), name


def test_readme_points_to_current_cover() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "docs/Asset/cover/YM-new-current.png" in readme


@pytest.mark.parametrize(("text", "expected"), [("2026-12-07", 4), ("2026-02-17", 1), ("2026-06-01", None)])
def test_apply_cover_is_idempotent(tmp_path: Path, text: str, expected: int | None) -> None:
    target = tmp_path / "YM-new-current.png"
    variant, changed = sc.apply_cover(dt.date.fromisoformat(text), target)
    assert (variant, changed) == (expected, True)
    assert target.read_bytes() == sc.cover_path(expected).read_bytes()

    variant, changed = sc.apply_cover(dt.date.fromisoformat(text), target)
    assert (variant, changed) == (expected, False)


def test_cli_writes_github_output(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    current = tmp_path / "current.png"
    output = tmp_path / "out.txt"
    monkeypatch.setattr(sc, "CURRENT_COVER", current)
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))

    code = sc.main(["--date", "2026-10-20", "--apply", "--github-output"])
    assert code == 0
    assert current.read_bytes() == sc.cover_path(3).read_bytes()
    lines = output.read_text(encoding="utf-8").splitlines()
    assert "variant=3" in lines
    assert "changed=true" in lines
    assert f"path=docs/Asset/cover/{sc.VARIANTS[3]}" in lines
    assert "变体 3" in capsys.readouterr().out
