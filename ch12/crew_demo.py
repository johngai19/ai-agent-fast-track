"""第 12 章 12.1 节：CrewAI 同题小实现，角色分工式两段流水线。

检索员负责查语料并列要点，撰稿人负责把要点写成一段简报。
模型经 OpenRouter 接入：环境变量 OPENROUTER_API_KEY 提供钥，
MODEL_NAME 可覆盖默认模型（形如 openrouter/<厂商>/<模型>）。
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from crewai import LLM, Agent, Crew, Process, Task
from crewai.tools import BaseTool

_CORPUS = json.loads((Path(__file__).parent / "corpus.json").read_text(encoding="utf-8"))


class SearchCorpusTool(BaseTool):
    name: str = "search_corpus"
    description: str = "按关键词检索本地语料库，返回命中文档的编号、标题与摘要。"

    def _run(self, query: str) -> str:
        hits = [
            {"doc_id": d["doc_id"], "title": d["title"], "summary": d["body"][:60]}
            for d in _CORPUS if query in d["title"] or query in d["body"]
        ]
        return json.dumps(hits, ensure_ascii=False)


llm = LLM(model=os.environ.get("MODEL_NAME", "openrouter/deepseek/deepseek-chat-v3.1"))

researcher = Agent(
    role="检索员",
    goal="在语料库中查全与课题有关的文档，并逐条列出要点与文档编号",
    backstory="熟悉这套语料的目录结构，只依据检索到的文档作答。",
    tools=[SearchCorpusTool()],
    llm=llm,
    verbose=False,
)

writer = Agent(
    role="撰稿人",
    goal="把检索要点整理成一段连贯的简报，保留每条要点的文档编号",
    backstory="负责技术简报写作，不添加要点清单之外的事实。",
    llm=llm,
    verbose=False,
)

research_task = Task(
    description="检索语料库中与「护栏」有关的文档，列出要点清单，每条标注文档编号。",
    expected_output="带文档编号的要点清单",
    agent=researcher,
)

writing_task = Task(
    description="根据检索要点写一段 200 字以内的简报，说明护栏的两类形态与运行位置，保留文档编号。",
    expected_output="一段带文档编号的中文简报",
    agent=writer,
    context=[research_task],
)

crew = Crew(
    agents=[researcher, writer],
    tasks=[research_task, writing_task],
    process=Process.sequential,
)


if __name__ == "__main__":
    result = crew.kickoff()
    print(result.raw)
