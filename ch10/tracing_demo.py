"""第 10 章 10.6 节：自定义追踪处理器把 span 写到本地文件。

默认处理器把轨迹送到框架厂商的后台；这里注册一个本地处理器，
把每次运行的 span 名称与起止关系写入 trace.jsonl，便于离线检查。
云端运行方式同 basic_agent.py。
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

from agents import Agent, Runner, add_trace_processor, function_tool, trace
from agents.tracing import Span, Trace, TracingProcessor

from model import build_model
from research_tools import search_corpus

OUT = Path(__file__).parent / "trace.jsonl"


class LocalTraceProcessor(TracingProcessor):
    def on_trace_start(self, t: Trace) -> None:
        self._write({"event": "trace_start", "trace_id": t.trace_id,
                     "name": t.name, "group_id": t.group_id})

    def on_trace_end(self, t: Trace) -> None:
        self._write({"event": "trace_end", "trace_id": t.trace_id})

    def on_span_start(self, span: Span) -> None:
        pass

    def on_span_end(self, span: Span) -> None:
        data = span.span_data
        self._write({"event": "span", "type": type(data).__name__,
                     "name": getattr(data, "name", None)})

    def force_flush(self) -> None:
        pass

    def shutdown(self) -> None:
        pass

    @staticmethod
    def _write(record: dict) -> None:
        with OUT.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")


@function_tool
def search(query: str) -> list[dict]:
    """在本地语料库中按关键词检索，返回命中文档的编号、标题与摘要。"""
    return search_corpus(query)


agent = Agent(
    name="可追踪的研究助理",
    instructions="用 search 检索后用一段话回答问题，并说明依据的文档标题。",
    tools=[search],
    model=build_model(),
)


async def main() -> None:
    OUT.unlink(missing_ok=True)
    add_trace_processor(LocalTraceProcessor())
    with trace("课题检索", group_id="ch10-demo", metadata={"chapter": "10"}):
        result = await Runner.run(agent, "沙箱执行环境的工作区由什么描述？")
    print(result.final_output)
    lines = OUT.read_text(encoding="utf-8").strip().splitlines()
    print("本地轨迹记录条数：", len(lines))


if __name__ == "__main__":
    asyncio.run(main())
