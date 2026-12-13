"""从用户自然语言中解析所问之事与起课时间。"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Optional, Tuple
from zoneinfo import ZoneInfo

BEIJING_TZ = ZoneInfo("Asia/Shanghai")

# 匹配：2024-01-15 10:30 / 2024/1/15 10:30:00 / 2024年1月15日 10时30分
# 注意：中文「分」是分钟后缀（须吃掉），「秒」才是秒数；勿把「分」当成秒分隔符。
_DT_PATTERNS = [
    re.compile(
        r"(?P<y>\d{4})[-/年](?P<m>\d{1,2})[-/月](?P<d>\d{1,2})日?"
        r"[ T]?(?P<h>\d{1,2})[:时](?P<mi>\d{1,2})分?"
        r"(?:[:秒](?P<s>\d{1,2})秒?)?"
    ),
    re.compile(
        r"(?P<y>\d{4})-(?P<m>\d{1,2})-(?P<d>\d{1,2})"
        r"[ T](?P<h>\d{1,2}):(?P<mi>\d{1,2})(?::(?P<s>\d{1,2}))?"
    ),
]


def parse_matter_and_time(text: str) -> Tuple[str, Optional[datetime]]:
    """
    从用户文本解析所问之事与起课时间。
    未给出时间则返回 None，由核心使用当前北京时间。
    """
    raw = (text or "").strip()
    when: Optional[datetime] = None
    matter = raw

    for pat in _DT_PATTERNS:
        m = pat.search(raw)
        if not m:
            continue
        y = int(m.group("y"))
        mo = int(m.group("m"))
        d = int(m.group("d"))
        h = int(m.group("h"))
        mi = int(m.group("mi"))
        s = int(m.group("s") or 0)
        when = datetime(y, mo, d, h, mi, s, tzinfo=BEIJING_TZ)
        matter = (raw[: m.start()] + raw[m.end() :]).strip()
        break

    matter = re.sub(
        r"^(请问|帮我|麻烦|想问|起课|测一下|算一下)[:：\s]*",
        "",
        matter,
    ).strip(" ，,。．")
    if not matter:
        matter = "未具名之事"
    return matter, when
