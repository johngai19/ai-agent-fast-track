"""第 10 章 10.7 节：沙箱 Agent 在清单限定的工作区内统计文件。

工作区只包含清单放入的一份 notes.txt。Agent 通过 Shell 与 Filesystem
能力在沙箱会话内读文件并统计行数，宿主机其他目录不在清单范围内。

云端运行（沙箱工具需要支持工具调用的云端模型）：
  MODEL_BASE_URL=https://openrouter.ai/api/v1 MODEL_NAME=openai/gpt-4o-mini \
  MODEL_API_KEY=<钥> python sandbox_demo.py
"""
from __future__ import annotations

import asyncio
from pathlib import Path

from agents import RunConfig, Runner
from agents.run_config import SandboxRunConfig
from agents.sandbox import LocalFile, Manifest, SandboxAgent
from agents.sandbox.capabilities import Filesystem, Shell
from agents.sandbox.sandboxes import UnixLocalSandboxClient

from model import build_responses_model

NOTES = """Agent 循环由感知、决策、行动、观察四步组成。
工具调用由模型提议，程序负责校验与执行。
移交把会话控制权交给另一个 Agent。
护栏在输入与输出两侧执行检查。
会话保存跨轮历史，上下文是单次调用的输入。
沙箱把文件与命令限制在清单声明的工作区内。
"""


async def main() -> None:
    src = Path(__file__).parent / "notes_src.txt"
    src.write_text(NOTES, encoding="utf-8")
    manifest = Manifest(
        entries={"notes.txt": LocalFile(src=str(src))},
    )
    agent = SandboxAgent(
        name="沙箱统计员",
        instructions=(
            "你在沙箱工作区内工作。读取工作区根目录的 notes.txt，"
            "统计它的行数，并逐行给出每行的主题词。不要访问工作区之外的路径。"
        ),
        model=build_responses_model(),
        default_manifest=manifest,
        capabilities=[Filesystem(), Shell()],
    )
    result = await Runner.run(
        agent,
        "统计 notes.txt 的行数，并说明每一行的主题。",
        run_config=RunConfig(
            sandbox=SandboxRunConfig(client=UnixLocalSandboxClient()),
        ),
    )
    print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())
