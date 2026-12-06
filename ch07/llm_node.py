"""第 7 章：节点内调用真实模型。draft 节点经统一接入层口径的环境变量
（MODEL_BASE_URL / MODEL_NAME）调用本地 Ollama 的 lfm3:1.7b，
把证据条目压缩成一段简报文字。默认指向 http://127.0.0.1:11435/v1。
"""
import json
import os
import urllib.request
from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class S(TypedDict):
    evidence: list
    briefing: str


def chat(messages, temperature=0.3):
    base = os.environ.get("MODEL_BASE_URL", "http://127.0.0.1:11435/v1").rstrip("/")
    model = os.environ.get("MODEL_NAME", "lfm3:1.7b")
    payload = json.dumps({"model": model, "messages": messages, "temperature": temperature}).encode()
    req = urllib.request.Request(f"{base}/chat/completions", data=payload,
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode())
    return data["choices"][0]["message"]["content"]


def draft(state: S):
    joined = "\n".join(f"- {t}" for t in state["evidence"])
    text = chat([
        {"role": "system", "content": "你把给定的要点压缩成一段不超过 120 字的中文简报，只输出简报正文。"},
        {"role": "user", "content": joined},
    ])
    return {"briefing": text.strip()}


def main():
    g = StateGraph(S)
    g.add_node("draft", draft)
    g.add_edge(START, "draft")
    g.add_edge("draft", END)
    app = g.compile()
    out = app.invoke({"evidence": [
        "LangGraph 的检查点在每个节点执行后保存状态快照。",
        "SqliteSaver 把检查点写入 SQLite 文件，进程重启后可凭 thread_id 恢复。",
        "interrupt() 可在节点内暂停执行，等待人工决定后恢复。",
    ], "briefing": ""})
    print("briefing:", out["briefing"])
    assert len(out["briefing"]) >= 20, "简报过短"
    print("PASS llm_node")


if __name__ == "__main__":
    main()
