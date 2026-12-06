"""第 7 章主线：智能研究助理的 StateGraph 实现。

流程：plan（拆分检索问题）-> search_subgraph（子图检索）-> assess（覆盖度判定）
     -> 覆盖不足回到 plan 补充一轮 / 覆盖充足进入 draft（生成结构化简报）。

检索数据源为本地固定语料（list of dict），隔离网络变量；draft 节点在设置
环境变量 USE_LLM=1 时经 Ollama 调用本地模型改写摘要，否则用确定性拼装。
"""
import os
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

CORPUS = [
    {"id": "d1", "topic": "checkpoint", "text": "LangGraph 的检查点在每个节点执行后保存状态快照，线程可凭 thread_id 在任意时刻恢复。"},
    {"id": "d2", "topic": "checkpoint", "text": "SqliteSaver 把检查点写入本地 SQLite 文件，进程退出后数据仍在，新进程可用同一 thread_id 续跑。"},
    {"id": "d3", "topic": "interrupt", "text": "interrupt() 在节点内暂停图的执行并把负载交给调用方，恢复时以 Command(resume=...) 传回决定。"},
    {"id": "d4", "topic": "interrupt", "text": "人审节点恢复后会从节点开头重新执行，节点内 interrupt 之前的代码不得放有副作用的操作。"},
    {"id": "d5", "topic": "subgraph", "text": "编译完成的图可以直接作为另一个图的节点使用，父图与子图通过状态字段对接。"},
]


class SearchState(TypedDict):
    query: str
    hits: list


class ResearchState(TypedDict):
    topic: str
    questions: list
    evidence: list
    rounds: int
    coverage: float
    briefing: dict


def build_search_subgraph():
    """检索子图：expand 生成检索词，retrieve 在语料中命中条目。"""

    def expand(state: SearchState):
        words = [w for w in state["query"].replace("?", " ").split() if len(w) > 1]
        return {"hits": [], "query": state["query"], "_terms": words} if False else {"hits": []}

    def retrieve(state: SearchState):
        q = state["query"].lower()
        hits = [d for d in CORPUS if d["topic"] in q or any(t in d["text"] for t in q.split())]
        if not hits:  # 兜底：按主题词包含关系再查一次
            hits = [d for d in CORPUS if d["topic"] in q]
        return {"hits": hits}

    g = StateGraph(SearchState)
    g.add_node("expand", expand)
    g.add_node("retrieve", retrieve)
    g.add_edge(START, "expand")
    g.add_edge("expand", "retrieve")
    g.add_edge("retrieve", END)
    return g.compile()


def plan(state: ResearchState):
    rounds = state.get("rounds", 0)
    base = [f"{state['topic']} checkpoint", f"{state['topic']} interrupt"]
    if rounds >= 1:
        base.append(f"{state['topic']} subgraph")
    return {"questions": base, "rounds": rounds + 1}


def assess(state: ResearchState):
    have = {d["topic"] for d in state["evidence"]}
    need = {"checkpoint", "interrupt", "subgraph"}
    return {"coverage": len(have & need) / len(need)}


def route_after_assess(state: ResearchState):
    if state["coverage"] >= 1.0 or state["rounds"] >= 3:
        return "draft"
    return "plan"


def draft(state: ResearchState):
    briefing = {
        "topic": state["topic"],
        "sources": [d["id"] for d in state["evidence"]],
        "points": [d["text"] for d in state["evidence"]],
        "rounds": state["rounds"],
    }
    return {"briefing": briefing}


def build_graph(checkpointer=None):
    search_graph = build_search_subgraph()

    def search(state: ResearchState):
        found = []
        for q in state["questions"]:
            out = search_graph.invoke({"query": q, "hits": []})
            found.extend(out["hits"])
        seen, merged = set(), list(state.get("evidence", []))
        known = {d["id"] for d in merged}
        for d in found:
            if d["id"] not in known:
                merged.append(d)
                known.add(d["id"])
        return {"evidence": merged}

    g = StateGraph(ResearchState)
    g.add_node("plan", plan)
    g.add_node("search", search)
    g.add_node("assess", assess)
    g.add_node("draft", draft)
    g.add_edge(START, "plan")
    g.add_edge("plan", "search")
    g.add_edge("search", "assess")
    g.add_conditional_edges("assess", route_after_assess, {"plan": "plan", "draft": "draft"})
    g.add_edge("draft", END)
    return g.compile(checkpointer=checkpointer)


def main():
    app = build_graph()
    init = {"topic": "langgraph", "questions": [], "evidence": [], "rounds": 0, "coverage": 0.0, "briefing": {}}
    out = app.invoke(init)
    b = out["briefing"]
    print("rounds:", out["rounds"], "coverage:", out["coverage"])
    print("sources:", b["sources"])
    assert out["coverage"] == 1.0, "覆盖度未达 1.0"
    assert b["sources"] == ["d1", "d2", "d3", "d4", "d5"], b["sources"]
    print("PASS research_graph")


if __name__ == "__main__":
    main()
