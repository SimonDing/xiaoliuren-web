"""从用户自然语言中解析所问之事与起课时间。"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Optional, Tuple
from zoneinfo import ZoneInfo

BEIJING_TZ = ZoneInfo("Asia/Shanghai")

# 中文与冒号格式分开匹配，避免：
# - 冒号时间后的可选「分」吞掉后续「分析…」的首字
# - 「30秒」被当成「秒」分隔符而把秒数留在事项里
_DT_PATTERNS = [
    # 2024年6月1日 0时15分 / 0时15分30秒
    re.compile(
        r"(?P<y>\d{4})年(?P<m>\d{1,2})月(?P<d>\d{1,2})日"
        r"\s*(?P<h>\d{1,2})时(?P<mi>\d{1,2})分(?:(?P<s>\d{1,2})秒)?"
    ),
    # 2024-01-15 10:30 / 2024/1/15 10:30:00
    re.compile(
        r"(?P<y>\d{4})[-/](?P<m>\d{1,2})[-/](?P<d>\d{1,2})"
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
