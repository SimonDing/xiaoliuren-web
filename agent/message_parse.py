"""从用户自然语言中解析所问之事与起课时间。"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Optional, Tuple
from zoneinfo import ZoneInfo

BEIJING_TZ = ZoneInfo("Asia/Shanghai")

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


def parse_matter_and_time(text: str) -> Tuple[str, Optional[datetime]]:
    """
    从用户文本解析所问之事与起课时间。
    未给出时间则返回 None，由核心使用当前北京时间。
    """
    raw = (text or "").strip()
    when: Optional[datetime] = None
    matter = raw

    # 取全文中起始位置最早的命中；并列时取更长匹配，避免后出现的时间覆盖先前时间。
    best = None
    for pat in _DT_PATTERNS:
        m = pat.search(raw)
        if not m:
            continue
        if best is None or m.start() < best.start() or (
            m.start() == best.start() and m.end() > best.end()
        ):
            best = m

    if best is not None:
        y = int(best.group("y"))
        mo = int(best.group("m"))
        d = int(best.group("d"))
        h = int(best.group("h"))
        mi = int(best.group("mi"))
        s = int(best.group("s") or 0)
        when = datetime(y, mo, d, h, mi, s, tzinfo=BEIJING_TZ)
        matter = (raw[: best.start()] + raw[best.end() :]).strip()

    matter = re.sub(
        r"^(请问|帮我|麻烦|想问|起课|测一下|算一下)[:：\s]*",
        "",
        matter,
    ).strip(" ，,。．")
    if not matter:
        matter = "未具名之事"
    return matter, when
