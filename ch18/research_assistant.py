"""第 18 章 智能研究助理生产版（标准库实现）。

模块 多源检索（本地语料三源）-> 来源可信度标注 -> 证据整理
     -> 报告生成 -> 检查点落盘与中断恢复 -> 评估集回归。
模型环节以可替换的摘要函数占位，接口形状与模型实现一致。
"""
from __future__ import annotations

import hashlib
import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor
import os
import re
import sys
import tempfile

# ---------------------------------------------------------------- 配置与日志
CONFIG = {
    "per_source": int(os.environ.get("RA_PER_SOURCE", "2")),
    "trust_floor": float(os.environ.get("RA_TRUST_FLOOR", "0.6")),
    "workers": int(os.environ.get("RA_WORKERS", "3")),
    "eval_gate": float(os.environ.get("RA_EVAL_GATE", "1.0")),
}
logging.basicConfig(level=logging.INFO,
                    format='{"ts":"%(asctime)s","level":"%(levelname)s","msg":"%(message)s"}')
log = logging.getLogger("research_assistant")


# ---------------------------------------------------------------- 语料三源
SOURCES = {
    "docs": {"trust": 0.9, "label": "官方文档"},
    "papers": {"trust": 0.8, "label": "论文"},
    "web": {"trust": 0.5, "label": "网页摘录"},
}
CORPUS = [
    {"source": "docs", "id": "D-01", "title": "MCP 规范 工具原语",
     "text": "MCP 服务端通过 tools/list 暴露工具清单，工具以名称、说明与输入 Schema 描述，调用经 tools/call 完成。"},
    {"source": "docs", "id": "D-02", "title": "MCP 规范 资源原语",
     "text": "资源以 URI 标识，客户端可读取资源内容并订阅变更通知，资源适合承载文件与数据库记录一类只读数据。"},
    {"source": "papers", "id": "P-01", "title": "ReAct 论文摘要",
     "text": "ReAct 把推理轨迹与行动交替生成，模型在每一步行动后读取观察结果，再决定下一步行动。"},
    {"source": "papers", "id": "P-02", "title": "长上下文使用测量",
     "text": "相关信息位于上下文中段时，模型的利用率明显低于位于首尾时，输入变长后该现象更明显。"},
    {"source": "web", "id": "W-01", "title": "框架版本发布说明摘录",
     "text": "新版本把检查点存储改为显式配置，旧版的隐式内存存储在生产部署中会丢失长任务状态。"},
    {"source": "web", "id": "W-02", "title": "社区经验帖摘录",
     "text": "有人反映工具数量超过三十个之后模型选错工具的比例上升，拆分工具集后有所改善。"},
]


def tokenize(text: str) -> set[str]:
    words = set(re.findall(r"[a-zA-Z][a-zA-Z0-9]+", text.lower()))
    chars = set()
    for seg in re.findall(r"[一-鿿]+", text):
        chars |= {seg[i:i + 2] for i in range(len(seg) - 1)}
    return words | chars


def search(query: str, per_source: int = 2) -> list[dict]:
    """多源检索。按词重叠打分，附来源可信度。"""
    q = tokenize(query)
    hits = []
    for doc in CORPUS:
        overlap = len(q & tokenize(doc["title"] + doc["text"]))
        if overlap:
            hits.append({**doc, "score": overlap,
                         "trust": SOURCES[doc["source"]]["trust"],
                         "trust_label": SOURCES[doc["source"]]["label"]})
    hits.sort(key=lambda h: (-h["score"], -h["trust"]))
    kept, counts = [], {}
    for h in hits:
        if counts.get(h["source"], 0) >= per_source:
            continue
        counts[h["source"]] = counts.get(h["source"], 0) + 1
        kept.append(h)
    return kept


# ---------------------------------------------------------------- 检查点
class Checkpoint:
    def __init__(self, path: str):
        self.path = path

    def save(self, task_id: str, stage: str, payload: dict) -> None:
        record = {"task_id": task_id, "stage": stage, "payload": payload}
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(record, f, ensure_ascii=False)

    def load(self) -> dict | None:
        if not os.path.exists(self.path):
            return None
        with open(self.path, encoding="utf-8") as f:
            return json.load(f)


# ---------------------------------------------------------------- 报告
def build_report(question: str, hits: list[dict]) -> str:
    lines = [f"# 研究简报 {question}", ""]
    for h in hits:
        lines.append(f"## 证据 {h['id']} 来源 {h['trust_label']} 可信度 {h['trust']}")
        lines.append(h["text"])
        lines.append("")
    low = [h for h in hits if h["trust"] < 0.6]
    if low:
        lines.append("## 使用说明")
        lines.append("下列证据来自可信度较低的来源，引用时需要与高可信度来源相互印证 "
                     + "、".join(h["id"] for h in low) + "。")
    return "\n".join(lines)


def search_parallel(questions: list[str]) -> dict[str, list[dict]]:
    """子代理并行检索。每个子问题独立检索，结果按子问题汇合。"""
    with ThreadPoolExecutor(max_workers=CONFIG["workers"]) as pool:
        results = list(pool.map(search, questions))
    merged = dict(zip(questions, results))
    for q, hits in merged.items():
        log.info("subagent_search q=%s hits=%d", q, len(hits))
    return merged


def run_task(question: str, ckpt: Checkpoint, resume: bool = False,
             stop_after: str | None = None) -> dict:
    task_id = hashlib.sha256(question.encode()).hexdigest()[:12]
    stages = ["search", "report", "done"]
    state = ckpt.load() if resume else None
    start = 0
    hits = []
    if state and state["task_id"] == task_id:
        start = stages.index(state["stage"]) + 1
        hits = state["payload"].get("hits", [])
    for stage in stages[start:]:
        if stage == "search":
            hits = search(question)
            ckpt.save(task_id, "search", {"hits": hits})
        elif stage == "report":
            report = build_report(question, hits)
            ckpt.save(task_id, "report", {"hits": hits, "report": report})
        elif stage == "done":
            saved = ckpt.load()
            ckpt.save(task_id, "done", saved["payload"])
            return {"task_id": task_id, "resumed_from": stages[start - 1] if start else None,
                    "hits": len(hits), "report": saved["payload"]["report"]}
        if stop_after == stage:
            return {"task_id": task_id, "stopped_after": stage, "hits": len(hits)}
    raise RuntimeError("unreachable")


# ---------------------------------------------------------------- 评估集
EVAL_SET = [
    {"q": "MCP 工具原语如何暴露工具清单", "expect_ids": {"D-01"}, "min_hits": 1},
    {"q": "ReAct 如何交替推理与行动", "expect_ids": {"P-01"}, "min_hits": 1},
    {"q": "长上下文中段信息利用率", "expect_ids": {"P-02"}, "min_hits": 1},
    {"q": "检查点存储在生产部署中的问题", "expect_ids": {"W-01"}, "min_hits": 1},
    {"q": "资源原语适合承载什么数据", "expect_ids": {"D-02"}, "min_hits": 1},
    {"q": "火星探测车的电池规格", "expect_ids": set(), "min_hits": 0},
]


def run_eval() -> dict:
    rows, passed = [], 0
    for case in EVAL_SET:
        hits = search(case["q"])
        got = {h["id"] for h in hits}
        ok = case["expect_ids"] <= got and len(hits) >= case["min_hits"]
        if not case["expect_ids"]:
            ok = len(hits) == 0
        passed += ok
        rows.append({"q": case["q"], "got": sorted(got), "passed": ok})
    return {"total": len(EVAL_SET), "passed": passed, "rows": rows}


def main() -> None:
    with tempfile.TemporaryDirectory() as td:
        ckpt = Checkpoint(os.path.join(td, "ckpt.json"))
        q = "MCP 工具原语与资源原语的区别"
        first = run_task(q, ckpt, stop_after="search")
        print("FIRST", json.dumps(first, ensure_ascii=False))
        second = run_task(q, ckpt, resume=True)
        print("RESUMED_FROM", second["resumed_from"], "HITS", second["hits"])
        print(second["report"])
    subs = search_parallel(["MCP 工具原语如何暴露工具清单", "ReAct 如何交替推理与行动",
                            "检查点存储在生产部署中的问题"])
    print("PARALLEL subquestions=3 hits=", {k: len(v) for k, v in subs.items()})
    ev = run_eval()
    print(f"EVAL passed={ev['passed']}/{ev['total']}")
    rate = ev["passed"] / ev["total"]
    print("EVAL_GATE", "PASS" if rate >= CONFIG["eval_gate"] else "FAIL", f"rate={rate:.2f}")
    for row in ev["rows"]:
        print(json.dumps(row, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
