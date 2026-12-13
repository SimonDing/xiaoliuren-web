"""从用户自然语言中解析所问之事与起课时间。"""


import re
from datetime import datetime
from typing import Optional, Tuple
from zoneinfo import ZoneInfo

BEIJING_TZ = ZoneInfo("Asia/Shanghai")

# 非贪婪匹配 @agent1…；在年份形态（2024- / 2024年）或非地址字符前停下，避免吞掉紧邻日期。
_AGENT_ADDR_MENTION = re.compile(
    r"@agent1[0-9a-z]+?(?=(?:\d{4}[-/年])|[^0-9a-z]|$)",
    re.IGNORECASE,
)


def strip_agent_mentions(
    text: str,
    *,
    agent_name: str = "",
    agent_address: str = "",
    extra_names: tuple[str, ...] = (),
    extra_addresses: tuple[str, ...] = (),
) -> str:
    """去掉 ASI:One 等客户端附带的 @agent 地址 / @显示名，避免污染所问之事。"""
    raw = text or ""
    addresses = [a for a in (agent_address, *extra_addresses) if a]
    names = [n for n in (agent_name, *extra_names) if n]
    # 先精确剥离已知地址/名称（含运行时 ctx.agent.address），再套通用模式
    for addr in addresses:
        raw = re.sub(re.escape("@" + addr), "", raw, flags=re.IGNORECASE)
    for name in names:
        raw = re.sub(re.escape("@" + name), "", raw, flags=re.IGNORECASE)
    raw = _AGENT_ADDR_MENTION.sub("", raw)
    return raw.strip()


# 日期与时间各自用中文/数字两套写法，再组合成四种组合。
# 避免把「分」挂在冒号时间后（会吞「分析…」），也避免把「秒」当成分隔符。
_DATE_CN = r"(?P<y>\d{4})年(?P<m>\d{1,2})月(?P<d>\d{1,2})日"
_DATE_NUM = r"(?P<y>\d{4})[-/](?P<m>\d{1,2})[-/](?P<d>\d{1,2})"
_TIME_CN = r"(?P<h>\d{1,2})时(?P<mi>\d{1,2})分(?:(?P<s>\d{1,2})秒)?"
_TIME_NUM = r"(?P<h>\d{1,2}):(?P<mi>\d{1,2})(?::(?P<s>\d{1,2}))?"

_DT_PATTERNS = [
    re.compile(_DATE_CN + r"\s*" + _TIME_CN),  # 2024年6月1日 0时15分30秒
    re.compile(_DATE_CN + r"\s*" + _TIME_NUM),  # 2024年6月1日 10:30
    re.compile(_DATE_NUM + r"[ T]" + _TIME_CN),  # 2024-01-15 10时30分
    re.compile(_DATE_NUM + r"[ T]" + _TIME_NUM),  # 2024-01-15 10:30:00
]


def _match_to_datetime(m: re.Match[str]) -> datetime:
    return datetime(
        int(m.group("y")),
        int(m.group("m")),
        int(m.group("d")),
        int(m.group("h")),
        int(m.group("mi")),
        int(m.group("s") or 0),
        tzinfo=BEIJING_TZ,
    )


def parse_matter_and_time(text: str) -> Tuple[str, Optional[datetime]]:
    """
    从用户文本解析所问之事与起课时间。
    未给出时间则返回 None，由核心使用当前北京时间。
    若文中出现了时间形态但均无法构成合法 datetime，则抛出 ValueError。
    """
    raw = (text or "").strip()
    when: Optional[datetime] = None
    matter = raw

    # 收集全部命中，按起始位置升序、长度降序；跳过无法构成合法 datetime 的命中。
    candidates: list[re.Match[str]] = []
    for pat in _DT_PATTERNS:
        candidates.extend(pat.finditer(raw))
    candidates.sort(key=lambda m: (m.start(), -(m.end() - m.start())))

    # 去掉选用时间之前（含）已尝试的时间片段，避免非法时间残留在事项里。
    parts: list[str] = []
    cursor = 0
    found_valid = False
    for m in candidates:
        if m.start() < cursor:
            continue
        try:
            candidate = _match_to_datetime(m)
        except ValueError:
            parts.append(raw[cursor : m.start()])
            cursor = m.end()
            continue
        parts.append(raw[cursor : m.start()])
        cursor = m.end()
        when = candidate
        parts.append(raw[cursor:])
        matter = "".join(parts).strip()
        found_valid = True
        break

    if candidates and not found_valid:
        # 有时间形态但全部非法：从事项中剔除这些片段后报错，避免静默改用当前时间。
        parts.append(raw[cursor:])
        matter = "".join(parts).strip() or "未具名之事"
        raise ValueError(
            f"检测到时间但无法解析为有效日期时间（事项：「{matter}」），"
            "请检查月/日/时/分是否合法"
        )

    matter = re.sub(
        r"^(请问|帮我|麻烦|想问|起课|测一下|算一下)[:：\s]*",
        "",
        matter,
    ).strip(" ，,。．")
    if not matter:
        matter = "未具名之事"
    return matter, when
