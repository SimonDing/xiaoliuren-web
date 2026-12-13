"""
小六壬 Fetch uAgent：接收 ChatMessage，按时间起课并以中文回复。

依赖 Agent Chat Protocol（uagents_core.contrib.protocols.chat）。
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Optional, Tuple
from uuid import uuid4
from zoneinfo import ZoneInfo

from uagents import Agent, Context, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement,
    ChatMessage,
    TextContent,
    chat_protocol_spec,
)

from xiaoliuren_core import BEIJING_TZ, cast_xiaoliuren

# 占位：部署到 Agentverse 后替换为真实名称与地址
AGENT_NAME = "XiaoliurenAgent"  # TODO: 填写正式 Agent 名称
AGENT_ADDRESS = "agent1q..."  # TODO: 填写正式 Agent 地址

agent = Agent(name=AGENT_NAME, port=8000, mailbox=True)
chat_proto = Protocol(spec=chat_protocol_spec)

# 匹配：2024-01-15 10:30 / 2024/1/15 10:30:00 / 2024年1月15日 10时30分
_DT_PATTERNS = [
    re.compile(
        r"(?P<y>\d{4})[-/年](?P<m>\d{1,2})[-/月](?P<d>\d{1,2})日?"
        r"[ T]?(?P<h>\d{1,2})[:时](?P<mi>\d{1,2})(?:[:分](?P<s>\d{1,2})秒?)?"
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

    # 去掉常见前缀
    matter = re.sub(
        r"^(请问|帮我|麻烦|想问|起课|测一下|算一下)[:：\s]*",
        "",
        matter,
    ).strip(" ，,。．")
    if not matter:
        matter = "未具名之事"
    return matter, when


def create_text_chat(text: str) -> ChatMessage:
    return ChatMessage(
        timestamp=datetime.now(timezone.utc),
        msg_id=uuid4(),
        content=[TextContent(type="text", text=text)],
    )


@agent.on_event("startup")
async def on_startup(ctx: Context):
    ctx.logger.info(f"Agent name={ctx.agent.name} address={ctx.agent.address}")
    ctx.logger.info("小六壬 Agent 已启动；发送所问之事与可选时间即可起课。")


@chat_proto.on_message(ChatMessage)
async def handle_chat_message(ctx: Context, sender: str, msg: ChatMessage):
    # 1) 先确认收到
    await ctx.send(
        sender,
        ChatAcknowledgement(
            timestamp=datetime.now(timezone.utc),
            acknowledged_msg_id=msg.msg_id,
        ),
    )

    user_text = ""
    for item in msg.content:
        if isinstance(item, TextContent):
            user_text += item.text

    try:
        matter, when = parse_matter_and_time(user_text)
        result = cast_xiaoliuren(matter, when)
        reply = result.format_chinese()
    except Exception as exc:  # noqa: BLE001 — 回复用户可读错误
        ctx.logger.error(f"起课失败: {exc}")
        reply = f"起课失败：{exc}。请发送如「求财运 2024-01-15 10:30」或仅「今日诸事」。"

    await ctx.send(sender, create_text_chat(reply))


@chat_proto.on_message(ChatAcknowledgement)
async def handle_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
    ctx.logger.debug(f"Ack from {sender}: {msg.acknowledged_msg_id}")


agent.include(chat_proto, publish_manifest=True)

if __name__ == "__main__":
    agent.run()
