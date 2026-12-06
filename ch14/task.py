"""第 13、14 章共用题目与判定口径。

同题同输入：六个框架各实现一遍「智能研究助理」的最小完整形态——
给定课题，先调用 search_corpus 检索本地语料，再依据检索结果产出
结构化简报（主题、要点、来源编号）。判定项对六个实现完全相同：
1. 至少调用一次检索工具；
2. 产出可解析为 {topic, points, sources} 结构；
3. points 不少于 2 条，sources 不少于 1 个且编号真实存在于语料中；
4. 要点文本能在来源文档原文中找到依据（关键词重合检查）。
"""
import json
from pathlib import Path

TASK_INPUT = "请检索语料库中与护栏有关的文档，生成一份简报：给出主题、不少于两条要点，每条要点标注来源文档编号。"
KEYWORD = "护栏"

def load_corpus(here: Path) -> list:
    return json.loads((here / "corpus.json").read_text(encoding="utf-8"))

def search_corpus(corpus: list, query: str) -> str:
    hits = [
        {"doc_id": d["doc_id"], "title": d["title"], "body": d["body"]}
        for d in corpus if query in d["title"] or query in d["body"]
    ]
    return json.dumps(hits, ensure_ascii=False)

def check(briefing: dict, corpus: list, tool_calls: int) -> None:
    valid_ids = {d["doc_id"] for d in corpus}
    assert tool_calls >= 1, "未调用检索工具"
    assert briefing.get("topic"), "缺少 topic"
    points = briefing.get("points") or []
    sources = briefing.get("sources") or []
    assert len(points) >= 2, f"要点不足 2 条：{points}"
    assert sources and all(s in valid_ids for s in sources), f"来源编号无效：{sources}"
    bodies = " ".join(d["body"] for d in corpus if d["doc_id"] in sources)
    grounded = sum(1 for p in points if any(p[i:i+4] in bodies for i in range(max(0, len(p)-3))))
    assert grounded >= 1, "要点与来源原文无关键词重合"
    print("PASS check: topic=%s points=%d sources=%s tool_calls=%d" % (briefing["topic"], len(points), sources, tool_calls))
