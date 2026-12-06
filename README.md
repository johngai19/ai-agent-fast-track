# 《快速学会 AI Agent 技术》配套源码

本书全部示例代码的配套仓库，按章组织，可独立运行。本仓库只包含配套源码、测试语料与运行记录，不包含书稿正文。

全书示例共用同一套接入层口径：模型调用只通过环境变量切换端点与模型，代码本身不改。本地运行时指向本地 Ollama 的兼容端点，云端运行时指向公开平台的兼容端点（本书以 OpenRouter 为例）。

## 章节与目录对应表

| 目录 | 章节 | 主要内容 | 运行入口 |
|---|---|---|---|
| `ch01/` | 第 1 章 Agent 是什么：从聊天机器人到能干活的智能体 | 最小 Agent 循环、四种运行场景 | `python3 ch01/run_demos.py --scenario normal`（另有 `soldout` / `stuck_timeout` / `stuck_no_progress`） |
| `ch02/` | 第 2 章 搭好实验台：双环境与统一接入层 | 统一接入层、mock 后端、双环境切换验证 | `python3 ch02/test_switch.py`；`python3 ch02/run_real_demo.py` |
| `ch03/` | 第 3 章 提示工程与结构化输出 | JSON Schema、带校验与重试的抽取器 | `python3 ch03/run_extract.py` |
| `ch04/` | 第 4 章 工具调用与函数注册 | 工具注册表、Agent 循环、工具测试 | `python3 ch04/run_real.py`；`python3 ch04/test_tools.py` |
| `ch05/` | 第 5 章 Vercel AI SDK：TypeScript 流式 Agent | 流式生成、结构化输出、重试、HTTP 服务 | `cd ch05 && npm install` 后 `npx tsx basic.ts` / `agent.ts` / `case-triage.ts` / `server.ts` |
| `ch06/` | 第 6 章 LangChain：生态最全的入门路线 | 模型、提示、工具、记忆、检索与中间件 | `python3 ch06/agent_demo.py`（本章用独立环境，见 `ch06/requirements.txt`） |
| `ch07/` | 第 7 章 LangGraph：把 Agent 画成图 | 状态图、SQLite 检查点与恢复、人工审核中断、多 Agent 监督 | `python3 ch07/research_graph.py`；`checkpoint_resume.py`；`human_review.py`；`supervisor_multi.py` |
| `ch08/` | 第 8 章 Pydantic AI：类型安全的 Python Agent | 类型化 Agent、委派、Harness 存储、可测试性 | `python3 ch08/typed_agent.py`；`delegation.py`；`testability.py` |
| `ch09/` | 第 9 章 Claude Agent SDK：编码类 Agent 的同源引擎 | 基础查询、子 Agent 会话、工具与权限 | `python3 ch09/basic_query.py`；`subagent_session.py`；`tools_permissions.py` |
| `ch10/` | 第 10 章 OpenAI Agents SDK：移交与护栏 | 移交、护栏、会话、追踪、沙箱 | `python3 ch10/basic_agent.py`；`handoffs_demo.py`；`guardrails_demo.py`；`triage_desk.py`（本章用独立环境） |
| `ch11/` | 第 11 章 MCP：让工具一次编写、处处可用 | MCP 研究服务与三种客户端接法 | 先 `python3 ch11/research_server.py`，再运行 `client_http.py` / `client_raw.py` / `client_pydantic_ai.py` / `client_openai_agents.py`（本章用独立环境） |
| `ch12/` | 第 12 章 速览与选型：CrewAI、Mastra、LlamaIndex 及其它 | 三个框架的同题速览与选型检查 | `python3 ch12/crew_demo.py`；`python3 ch12/llama_demo.py`；`python3 ch12/misc_check.py`；Mastra 版在 `ch12/mastra/`（本章按框架分独立环境） |
| `ch13/` | 第 13 章 横向对比：同一项目的六种实现（上） | 同题同判定：LangGraph / Pydantic AI / OpenAI Agents 三种实现 | `python3 ch13/langgraph_impl.py`；`pydantic_ai_impl.py`；`openai_agents_impl.py`（题目与判定在 `task.py`） |
| `ch14/` | 第 14 章 横向对比：同一项目的六种实现（下） | 同题同判定：LangChain / Claude Agent SDK / Vercel AI SDK 三种实现 | `python3 ch14/langchain_impl.py`；`claude_impl.py`；`npx tsx ch14/vercel_impl.ts`（题目与判定在 `task.py`） |
| `ch15/` | 第 15 章 评估、观测与安全 | 评估集与评估运行、提示注入演示、语料投毒样例 | `python3 ch15/eval_demo.py`；`injection_demo.py`；`agent.py` |
| `ch16/` | 第 16 章 部署与上线 | 研究助理服务化封装、冒烟测试、上线检查清单 | `python3 ch16/service.py`；`python3 ch16/smoke_test.py`；清单见 `ch16/DEPLOY_CHECKLIST.md` |
| `appendix-b/` | 附录 B 小模型能力边界实测 | 五项统一测试（工具调用、结构化抽取、多步计划、来源整理、约束遵循） | `python3 appendix-b/boundary_test.py <model> [base_url]` |
| `runs/` | 运行记录 | 各章真实运行日志与附录 B 测试结果，按章分目录 | — |

依赖版本以附录 A 的版本锁定表为准：根目录 `requirements.txt` 为根环境的锁定清单，第 5 章与第 12 章 Mastra 目录的 `package.json` / `package-lock.json` 为 TypeScript 侧的锁定清单。

## 环境准备

- Python 3.12.3（本书最低要求 Python 3.11 以上）
- Node.js 22（第 5、12、14 章的 TypeScript 示例使用）
- 本地模型（可选）：Ollama 0.40.19 或更新的稳定版，演示模型 `lfm3:1.7b`

安装根环境依赖：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

第 6、10、11、12 章使用各自的独立环境（依赖冲突隔离），按各章目录内的 `requirements.txt` 或 `package.json` 单独安装；其余章节共用根环境。

## 配置模型端点

全书示例共用三个环境变量（第 2 章接入层口径）：

| 变量 | 含义 |
|---|---|
| `MODEL_BASE_URL` | OpenAI 兼容端点的地址 |
| `MODEL_NAME` | 模型名 |
| `MODEL_API_KEY` | 对应平台的 API 钥（只经环境变量提供，不要写进代码或提交进仓库） |

云端运行（OpenRouter）：先在 [OpenRouter](https://openrouter.ai) 注册并创建 API 钥，然后：

```bash
export MODEL_BASE_URL=https://openrouter.ai/api/v1
export MODEL_NAME=deepseek/deepseek-chat-v3.1
export MODEL_API_KEY=<你的 OpenRouter API 钥>
```

本地运行（Ollama）：

```bash
ollama pull lfm3:1.7b
export MODEL_BASE_URL=http://localhost:11434/v1
export MODEL_NAME=lfm3:1.7b
export MODEL_API_KEY=ollama
```

本地端点不校验 API 钥，`MODEL_API_KEY` 填任意占位值即可。两个例外：第 9 章 Claude Agent SDK 的示例使用 Anthropic 形态的变量名（`ANTHROPIC_BASE_URL` / `ANTHROPIC_AUTH_TOKEN` / `ANTHROPIC_MODEL`）；第 12 章的示例使用 `OPENROUTER_API_KEY`。各章目录内的代码注释写明了该章的变量口径。

## 复跑顺序

建议先跑第 2 章的接入层自检（`ch02/test_switch.py` 与 `run_real_demo.py`），确认端点与模型可用后，再按章号顺序推进。第 13 至 16 章的代码依赖前面章节的语料与判定口径，单独抽跑时请把对应目录整体取用，不要只取单个文件。运行现象与 `runs/` 里的记录不一致时，先核对三件事：依赖版本是否与锁定表一致、环境变量是否指向预期的端点与模型、语料文件是否完整。
