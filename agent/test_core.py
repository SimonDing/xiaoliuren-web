"""
对照测试：Python 起课结果须与原始 JS（agent/gen_expected.js 生成）一致。

生成期望值：
  node agent/gen_expected.js

然后运行：
  cd agent && pytest -q
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

from message_parse import parse_matter_and_time, strip_agent_mentions
from xiaoliuren_core import cast_xiaoliuren

_TEST_AGENT_NAME = "Xiao Liu Ren Divination Agent"
_TEST_AGENT_ADDR = "agent1q0fwqghctymz2qduc7wmu8gseg24jrww74ztavxpcrwt8drdela2zk05kps"

AGENT_DIR = Path(__file__).resolve().parent
EXPECTED_PATH = AGENT_DIR / "expected.json"
GEN_SCRIPT = AGENT_DIR / "gen_expected.js"


def _ensure_expected() -> list[dict]:
    """若不存在 expected.json，则调用 gen_expected.js 生成。"""
    if not EXPECTED_PATH.exists():
        subprocess.run(
            ["node", str(GEN_SCRIPT)],
            cwd=str(AGENT_DIR.parent),
            check=True,
            capture_output=True,
            text=True,
        )
    with EXPECTED_PATH.open(encoding="utf-8") as f:
        data = json.load(f)
    assert isinstance(data, list) and len(data) >= 5
    return data


@pytest.fixture(scope="module")
def expected_cases() -> list[dict]:
    return _ensure_expected()


def _cast_from_case(case: dict):
    inp = case["input"]
    when = datetime(inp["y"], inp["m"], inp["d"], inp["h"], inp["mi"], 0)
    return cast_xiaoliuren(case["matter"], when)


def test_at_least_five_cases(expected_cases):
    assert len(expected_cases) >= 5


@pytest.mark.parametrize("idx", range(5))
def test_matches_js_core_fields(expected_cases, idx):
    """前 5 个用例：农历、时辰、落宫、吉凶与原文断语须与 JS 一致。"""
    case = expected_cases[idx]
    got = _cast_from_case(case)

    assert got.lunar_month == case["lunar_month"], case["id"]
    assert got.lunar_day == case["lunar_day"], case["id"]
    assert got.lunar_month_cn == case["lunar_month_cn"], case["id"]
    assert got.lunar_day_cn == case["lunar_day_cn"], case["id"]
    assert got.is_leap == case["is_leap"], case["id"]
    assert got.shichen == case["shichen"], case["id"]
    assert got.shichen_zhi == case["shichen_zhi"], case["id"]
    assert got.palace == case["palace"], case["id"]
    assert got.nature == case["nature"], case["id"]
    assert got.short == case["short"], case["id"]
    assert got.poem == case["poem"], case["id"]
    assert got.tip == case["tip"], case["id"]
    assert got.overall == case["overall"], case["id"]
    assert got.path == case["path"], case["id"]
    assert got.score == case["score"], case["id"]


def test_all_generated_cases(expected_cases):
    """对 gen_expected.js 写出的全部用例做完整对照。"""
    for case in expected_cases:
        got = _cast_from_case(case)
        for key in (
            "lunar_year",
            "lunar_month",
            "lunar_day",
            "lunar_month_cn",
            "lunar_day_cn",
            "is_leap",
            "shichen",
            "shichen_zhi",
            "shichen_range",
            "palace",
            "nature",
            "short",
            "poem",
            "tip",
            "overall",
            "path",
            "score",
        ):
            assert getattr(got, key) == case[key], f"{case['id']}.{key}"


def test_default_uses_beijing_now():
    """未传时间时应能起课（使用当前北京时间），返回落宫为六宫之一。"""
    result = cast_xiaoliuren("临时一问")
    assert result.palace in {"大安", "留连", "速喜", "赤口", "小吉", "空亡"}
    assert result.shichen.endswith("时")
    assert "所问之事" in result.format_chinese()


def test_parse_chinese_datetime_does_not_leak_fen_suffix():
    """「…日 0时15分」中的「分」须被吃掉，不得拼进所问之事。"""
    matter, when = parse_matter_and_time("问失物 2024年6月1日 0时15分")
    assert matter == "问失物"
    assert when is not None
    assert (when.year, when.month, when.day, when.hour, when.minute) == (
        2024,
        6,
        1,
        0,
        15,
    )

    matter_only_dt, when2 = parse_matter_and_time("2024年6月1日 0时15分")
    assert matter_only_dt == "未具名之事"
    assert when2 is not None

    matter_iso, when3 = parse_matter_and_time("求财运 2024-01-15 10:30")
    assert matter_iso == "求财运"
    assert when3 is not None
    assert (when3.hour, when3.minute) == (10, 30)


def test_parse_colon_time_does_not_eat_following_fen_char():
    """冒号时间后紧跟「分析…」时，不得吞掉「分」。"""
    matter, when = parse_matter_and_time("2024-01-15 10:30分析财运")
    assert matter == "分析财运"
    assert when is not None
    assert (when.hour, when.minute, when.second) == (10, 30, 0)


def test_parse_chinese_seconds_suffix():
    """「0时15分30秒」须解析秒数，且「30秒」不得留在事项里。"""
    matter, when = parse_matter_and_time("签约可否 2024年6月1日 0时15分30秒")
    assert matter == "签约可否"
    assert when is not None
    assert (when.hour, when.minute, when.second) == (0, 15, 30)


def test_parse_mixed_datetime_formats():
    """中文日期+冒号时间、数字日期+中文时间均应解析。"""
    matter, when = parse_matter_and_time("求财运 2024年6月1日 10:30")
    assert matter == "求财运"
    assert when is not None
    assert (when.year, when.month, when.day, when.hour, when.minute) == (
        2024,
        6,
        1,
        10,
        30,
    )

    matter2, when2 = parse_matter_and_time("问失物 2024-01-15 10时30分")
    assert matter2 == "问失物"
    assert when2 is not None
    assert (when2.year, when2.month, when2.day, when2.hour, when2.minute) == (
        2024,
        1,
        15,
        10,
        30,
    )


def test_parse_prefers_earliest_datetime_in_text():
    """多段时间并存时，取文中最早出现的那段，而非模式列表中先命中的。"""
    matter, when = parse_matter_and_time(
        "2024-01-15 10:30 改约 2024-06-01 8时00分 求财运"
    )
    assert when is not None
    assert (when.year, when.month, when.day, when.hour, when.minute) == (
        2024,
        1,
        15,
        10,
        30,
    )
    assert "求财运" in matter
    assert "2024-01-15" not in matter


def test_parse_skips_invalid_earliest_datetime():
    """更早的非法时间（如 13 月）应跳过，改用后续合法时间，且非法片段不留在事项里。"""
    matter, when = parse_matter_and_time(
        "笔误 2024-13-01 10:30 改用 2024-06-01 8时00分 求财运"
    )
    assert when is not None
    assert (when.year, when.month, when.day, when.hour, when.minute) == (
        2024,
        6,
        1,
        8,
        0,
    )
    assert "2024-13-01" not in matter
    assert "2024-06-01" not in matter
    assert "求财运" in matter


def test_parse_all_invalid_datetimes_raises():
    """仅有非法时间时不得静默改用当前时间，应抛错。"""
    with pytest.raises(ValueError, match="无法解析为有效日期时间"):
        parse_matter_and_time("求财运 2024-13-01 10:30")


def test_strip_agent_mentions_keeps_following_date():
    """@agent 地址不得吞掉紧邻的日期；显示名提及也须去掉。"""
    glued = f"@{_TEST_AGENT_ADDR}2024-01-15 10:30 求财运"
    cleaned = strip_agent_mentions(
        glued,
        agent_name=_TEST_AGENT_NAME,
        agent_address=_TEST_AGENT_ADDR,
    )
    assert cleaned.startswith("2024-01-15")
    matter, when = parse_matter_and_time(cleaned)
    assert matter == "求财运"
    assert when is not None
    assert (when.year, when.month, when.day, when.hour, when.minute) == (
        2024,
        1,
        15,
        10,
        30,
    )

    named = f"@{_TEST_AGENT_NAME} 今日诸事"
    cleaned_name = strip_agent_mentions(
        named,
        agent_name=_TEST_AGENT_NAME,
        agent_address=_TEST_AGENT_ADDR,
    )
    assert cleaned_name == "今日诸事"
    assert _TEST_AGENT_NAME not in cleaned_name


def test_strip_unknown_runtime_address_glued_to_date():
    """运行时地址与硬编码不同、且紧贴日期时，仍不得吞掉年份。"""
    runtime_addr = "agent1qaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    assert runtime_addr != _TEST_AGENT_ADDR
    glued = f"@{runtime_addr}2024年6月1日 10:30 问失物"
    cleaned = strip_agent_mentions(
        glued,
        agent_name=_TEST_AGENT_NAME,
        agent_address=_TEST_AGENT_ADDR,
        extra_addresses=(runtime_addr,),
    )
    assert cleaned.startswith("2024年6月1日")
    matter, when = parse_matter_and_time(cleaned)
    assert matter == "问失物"
    assert when is not None
    assert (when.month, when.day, when.hour, when.minute) == (6, 1, 10, 30)

    # 即使未传入 extra_addresses，通用模式也应在年份前停下
    cleaned_generic = strip_agent_mentions(
        glued,
        agent_name=_TEST_AGENT_NAME,
        agent_address=_TEST_AGENT_ADDR,
    )
    assert "2024年6月1日" in cleaned_generic
    assert cleaned_generic.endswith("问失物") or "问失物" in cleaned_generic


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
