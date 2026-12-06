"""第 7 章：多 Agent 图。supervisor 节点按任务类型把工作分给两个 worker 节点，
worker 完成后回到 supervisor，全部子任务完成后进入汇总节点。
"""
from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class TeamState(TypedDict):
    tasks: list
    results: dict
    summary: str


def supervisor(state: TeamState):
    return {}


def route(state: TeamState):
    done = set(state["results"].keys())
    for t in state["tasks"]:
        if t not in done:
            return "researcher" if t.startswith("查") else "writer"
    return "summarize"


def researcher(state: TeamState):
    task = next(t for t in state["tasks"] if t not in state["results"])
    return {"results": {**state["results"], task: f"资料已核实：{task}"}}


def writer(state: TeamState):
    task = next(t for t in state["tasks"] if t not in state["results"])
    return {"results": {**state["results"], task: f"成稿段落：{task}"}}


def summarize(state: TeamState):
    return {"summary": "；".join(state["results"][t] for t in state["tasks"])}


def main():
    g = StateGraph(TeamState)
    g.add_node("supervisor", supervisor)
    g.add_node("researcher", researcher)
    g.add_node("writer", writer)
    g.add_node("summarize", summarize)
    g.add_edge(START, "supervisor")
    g.add_conditional_edges("supervisor", route,
                            {"researcher": "researcher", "writer": "writer", "summarize": "summarize"})
    g.add_edge("researcher", "supervisor")
    g.add_edge("writer", "supervisor")
    g.add_edge("summarize", END)
    app = g.compile()
    out = app.invoke({"tasks": ["查检查点实现", "写发布说明", "查人审恢复方式"], "results": {}, "summary": ""})
    print("summary:", out["summary"])
    assert len(out["results"]) == 3
    print("PASS supervisor_multi")


if __name__ == "__main__":
    main()
