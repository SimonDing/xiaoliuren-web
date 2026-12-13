# 小六壬 Fetch Agent（按时间起课）

![tag:innovationlab](https://img.shields.io/badge/innovationlab-3D8BD3)
![tag:hackathon](https://img.shields.io/badge/hackathon-5F43F1)

基于本仓库前端 `js/lunar.js` / `js/xiaoliuren.js` 的 Python 忠实移植，使用 [uAgents](https://github.com/fetchai/uAgents) 与 **Agent Chat Protocol** 提供对话式起课。

| 项 | 值 |
| --- | --- |
| Agent name | `小六壬起课 Xiao Liu Ren`（handle `@xiaoliuren`） |
| Agent address | `agent1q0fwqghctymz2qduc7wmu8gseg24jrww74ztavxpcrwt8drdela2zk05kps` |
| Agentverse | [Agent 主页](https://agentverse.ai/agents/details/agent1q0fwqghctymz2qduc7wmu8gseg24jrww74ztavxpcrwt8drdela2zk05kps/profile)（hosted） |

## 目录

| 文件 | 说明 |
| --- | --- |
| `xiaoliuren_core.py` | 农历换算 + 月日时起课 + 六宫断语 |
| `agent.py` | uAgents Chat Protocol 最小 Agent |
| `gen_expected.js` | 调用原始 JS 生成期望 JSON |
| `test_core.py` | pytest：Python 结果对齐 JS |
| `requirements.txt` | Python 依赖 |

## 环境

- Python 3.10+
- Node.js（仅生成/刷新测试期望值时需要）

```bash
cd agent
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 运行测试

先用原始 JS 生成金标准（会写入 `expected.json`）：

```bash
# 在仓库根目录
node agent/gen_expected.js
```

再跑 pytest：

```bash
cd agent
pytest -q
```

## 启动 Agent

```bash
cd agent
python agent.py
```

启动后日志会打印真实 `address`。可用 ASI:One / 另一 uAgent 向其发送 `ChatMessage`。

### 对话示例

- `今日诸事` — 用当前北京时间起课  
- `求财运 2024-01-15 10:30` — 指定公历墙钟（按 Asia/Shanghai）  
- `问失物 2024年6月1日 0时15分`

Agent 收到消息后会先回 `ChatAcknowledgement`，再回中文起课结果（农历、时辰、落宫、吉凶与断语）。

## 说明

- 本目录为独立 Agent 实现，**不修改**仓库内既有网页文件（`index.html`、`js/*`、`css` 等）。
- 默认时区：`Asia/Shanghai`（北京时间）。


## Agentverse 托管部署说明

托管运行时会自动提供 `agent` 对象，部署时去掉 `Agent(...)` 实例化与 `agent.run()`。核心模块不使用 `from __future__ import annotations`，否则托管环境中 `@dataclass` 会报 `AttributeError: 'NoneType' object has no attribute '__dict__'`。
