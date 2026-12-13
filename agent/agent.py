"""
小六壬 Fetch uAgent：接收 ChatMessage，按时间起课并以中文回复。

依赖 Agent Chat Protocol（uagents_core.contrib.protocols.chat）。
"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from uagents import Agent, Context, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement,
    ChatMessage,
    TextContent,
    chat_protocol_spec,
)

from message_parse import parse_matter_and_time, strip_agent_mentions
from xiaoliuren_core import cast_xiaoliuren

# 已部署到 Agentverse（hosted）
AGENT_NAME = "Xiao Liu Ren Divination Agent"
AGENT_ADDRESS = "agent1q0fwqghctymz2qduc7wmu8gseg24jrww74ztavxpcrwt8drdela2zk05kps"

agent = Agent(name=AGENT_NAME, port=8000, mailbox=True)
chat_proto = Protocol(spec=chat_protocol_spec)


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

    # 去掉 ASI:One 里 @agent 地址或 @显示名（含运行时地址），避免吞掉紧邻日期
    user_text = strip_agent_mentions(
        user_text,
        agent_name=AGENT_NAME,
        agent_address=AGENT_ADDRESS,
        extra_names=(ctx.agent.name, "xiaoliuren", "小六壬起课 Xiao Liu Ren"),
        extra_addresses=(ctx.agent.address,),
    )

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
