"""第 10 章共用工具：一个本地小型语料库上的检索与读取。

语料是随仓库提供的六篇短文档（corpus.json），主题均为 AI Agent 技术。
工具函数只做确定性检索，不调用模型。
"""
from __future__ import annotations

import json
from pathlib import Path

_CORPUS = json.loads((Path(__file__).parent / "corpus.json").read_text(encoding="utf-8"))


def search_corpus(query: str) -> list[dict]:
    """按关键词子串匹配标题与正文，返回命中文档的编号、标题与摘要。"""
    hits = []
    for doc in _CORPUS:
        if query in doc["title"] or query in doc["body"]:
            hits.append({"doc_id": doc["doc_id"], "title": doc["title"],
                         "summary": doc["body"][:60]})
    return hits


def fetch_doc(doc_id: str) -> str:
    """按编号返回文档全文；编号不存在时返回明确的错误字符串。"""
    for doc in _CORPUS:
        if doc["doc_id"] == doc_id:
            return doc["body"]
    return f"错误：语料库中不存在编号 {doc_id} 的文档"
