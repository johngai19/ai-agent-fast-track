"""第 13 章：智能研究助理的 LangGraph 实现。

图结构：plan（模型决定检索词）→ search（执行检索工具）→ write（模型据检索结果产出结构化简报）。
模型调用走 OpenAI 兼容端点（环境变量 MODEL_BASE_URL / MODEL_NAME / MODEL_API_KEY），
工具调用由图节点显式执行，状态在节点之间以 TypedDict 传递。
"""
import json
import os
import urllib.request
from pathlib import Path
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from task import KEYWORD, TASK_INPUT, check, load_corpus, search_corpus

HERE = Path(__file__).parent
CORPUS = load_corpus(HERE)


def chat(messages, tools=None):
    payload = {"model": os.environ["MODEL_NAME"], "messages": messages, "temperature": 0.2}
    if tools:
        payload["tools"] = tools
    req = urllib.request.Request(
        os.environ["MODEL_BASE_URL"].rstrip("/") + "/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {os.environ['MODEL_API_KEY']}"},
        method="POST")
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())["choices"][0]["message"]


TOOLS = [{
    "type": "function",
    "function": {
        "name": "search_corpus",
        "description": "按关键词检索本地语料库，返回命中文档的编号、标题与正文。",
        "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
    },
}]


class State(TypedDict):
    task: str
    tool_calls: int
    observations: str
    briefing: dict


def plan(state: State):
    msg = chat([
        {"role": "system", "content": "你是研究助理。先调用 search_corpus 检索语料，只检索一次，关键词用课题中的核心名词。"},
        {"role": "user", "content": state["task"]},
    ], tools=TOOLS)
    calls = msg.get("tool_calls") or []
    assert calls, "模型未提出工具调用"
    args = json.loads(calls[0]["function"]["arguments"])
    result = search_corpus(CORPUS, args.get("query") or KEYWORD)
    return {"tool_calls": state["tool_calls"] + 1, "observations": result}


def write(state: State):
    msg = chat([
        {"role": "system", "content": "依据检索结果输出 JSON，不要输出 JSON 以外的文字。格式：{\"topic\": \"主题\", \"points\": [\"要点1\", \"要点2\"], \"sources\": [\"文档编号\"]}。要点须忠实于检索结果原文，sources 填命中文档的编号。"},
        {"role": "user", "content": f"课题：{state['task']}\n检索结果：{state['observations']}"},
    ])
    text = msg["content"].strip().removeprefix("```json").removesuffix("```").strip()
    return {"briefing": json.loads(text)}


def build():
    g = StateGraph(State)
    g.add_node("plan", plan)
    g.add_node("write", write)
    g.add_edge(START, "plan")
    g.add_edge("plan", "write")
    g.add_edge("write", END)
    return g.compile()


def main():
    app = build()
    out = app.invoke({"task": TASK_INPUT, "tool_calls": 0, "observations": "", "briefing": {}})
    print(json.dumps(out["briefing"], ensure_ascii=False, indent=2))
    check(out["briefing"], CORPUS, out["tool_calls"])
    print("PASS langgraph_impl")


if __name__ == "__main__":
    main()
