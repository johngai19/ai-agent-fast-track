"""第 17 章 智能客服工单处理系统 生产版核心链路（标准库实现，模型环节以规则分类器占位）。

链路 工单进入 -> 分类 -> 知识检索 -> 工具调用（订单与物流模拟接口）
     -> 回复生成 -> 人工移交护栏判定 -> 会话状态落盘。
分类器接口与模型分类保持同一输入输出形状，替换分类实现不影响其余环节。
"""
from __future__ import annotations

import json
import logging
import os
import re
from dataclasses import dataclass, field

# ---------------------------------------------------------------- 配置与日志
CONFIG = {
    "confidence_floor": float(os.environ.get("TS_CONFIDENCE_FLOOR", "0.5")),
    "kb_top_k": int(os.environ.get("TS_KB_TOP_K", "2")),
    "env": os.environ.get("TS_ENV", "dev"),
}
logging.basicConfig(level=logging.INFO,
                    format='{"ts":"%(asctime)s","level":"%(levelname)s","msg":"%(message)s"}')
log = logging.getLogger("ticket_system")


# ---------------------------------------------------------------- 知识库
KNOWLEDGE = [
    {"id": "KB-01", "title": "退货政策", "keywords": ["退货", "退回", "不想要"],
     "body": "签收后七天内可申请退货，商品保持完好，定制类商品不支持退货。"},
    {"id": "KB-02", "title": "退款到账时间", "keywords": ["退款", "到账", "钱没退"],
     "body": "审核通过后原路退回，银行卡渠道一到三个工作日到账。"},
    {"id": "KB-03", "title": "发票开具", "keywords": ["发票", "开票", "抬头"],
     "body": "订单完成后可在订单页申请电子发票，抬头修改需在开具前提交。"},
    {"id": "KB-04", "title": "设备故障排查", "keywords": ["失灵", "故障", "坏了", "无法开机", "扫码枪"],
     "body": "设备类故障先确认供电与固件版本，全线失灵按紧急故障处理并升级值班工程师。"},
    {"id": "KB-05", "title": "物流进度查询", "keywords": ["快递", "物流", "到哪", "几天到"],
     "body": "物流进度以承运商回传为准，超过七十二小时无更新可发起催办。"},
]

# ---------------------------------------------------------------- 模拟业务接口
ORDERS = {
    "A1001": {"status": "已发货", "carrier": "顺丰", "tracking": "SF123456", "amount": 259.0},
    "A1002": {"status": "已签收", "carrier": "京东物流", "tracking": "JD998877", "amount": 89.5},
    "A1003": {"status": "待付款", "carrier": None, "tracking": None, "amount": 1299.0},
}
TRACKING = {
    "SF123456": ["已揽收", "到达深圳转运中心", "派送中"],
    "JD998877": ["已揽收", "到达广州分拨", "已签收"],
}


def query_order(order_id: str) -> dict:
    """工具 查订单。未知订单号返回结构化错误，不抛异常。"""
    if order_id not in ORDERS:
        return {"ok": False, "error": "order_not_found", "order_id": order_id}
    return {"ok": True, "order_id": order_id, **ORDERS[order_id]}


def query_tracking(tracking_no: str) -> dict:
    """工具 查物流轨迹。"""
    if tracking_no not in TRACKING:
        return {"ok": False, "error": "tracking_not_found", "tracking_no": tracking_no}
    return {"ok": True, "tracking_no": tracking_no, "events": TRACKING[tracking_no]}


# ---------------------------------------------------------------- 分类
CATEGORY_RULES = [
    ("设备故障", ["失灵", "故障", "坏了", "无法开机", "扫码枪", "发不出货"]),
    ("退款退货", ["退款", "退货", "退回", "钱没退"]),
    ("发票", ["发票", "开票", "抬头"]),
    ("物流咨询", ["快递", "物流", "到哪", "几天到"]),
    ("订单查询", ["订单", "查一下", "状态"]),
]
URGENCY_WORDS = ["全线", "紧急", "停产", "发不出货", "投诉", "曝光"]


def classify(text: str) -> dict:
    """规则分类器。输出形状与模型分类一致 类别、置信度、命中依据。"""
    scores = {}
    for cat, words in CATEGORY_RULES:
        hits = [w for w in words if w in text]
        if hits:
            scores[cat] = hits
    if not scores:
        return {"category": "其他", "confidence": 0.3, "evidence": []}
    cat = max(scores, key=lambda c: len(scores[c]))
    conf = min(0.55 + 0.15 * len(scores[cat]), 0.95)
    urgency = "高" if any(w in text for w in URGENCY_WORDS) else "普通"
    return {"category": cat, "confidence": round(conf, 2),
            "evidence": scores[cat], "urgency": urgency}


def retrieve(text: str, top_k: int = 2) -> list[dict]:
    """关键词重叠检索。返回带分数的知识条目。"""
    scored = []
    for item in KNOWLEDGE:
        score = sum(1 for kw in item["keywords"] if kw in text)
        if score:
            scored.append({**item, "score": score})
    scored.sort(key=lambda x: -x["score"])
    return scored[:top_k]


# ---------------------------------------------------------------- 护栏与移交
HANDOFF_RULES = [
    ("urgency_high", lambda t, c: c.get("urgency") == "高", "紧急程度为高，直接移交值班组"),
    ("low_confidence", lambda t, c: c["confidence"] < CONFIG["confidence_floor"], "分类置信度低于阈值"),
    ("money_dispute", lambda t, c: "赔偿" in t or "起诉" in t, "涉及赔偿或法律表述"),
    ("repeat_contact", lambda t, c: t.count("第") and "次" in t and "联系" in t, "多次联系未解决"),
]


@dataclass
class Session:
    ticket_id: str
    turns: list = field(default_factory=list)
    state: str = "open"

    def add_turn(self, role: str, content: str) -> None:
        self.turns.append({"role": role, "content": content})


def check_handoff(text: str, cls: dict) -> dict:
    for name, fn, reason in HANDOFF_RULES:
        if fn(text, cls):
            return {"handoff": True, "rule": name, "reason": reason}
    return {"handoff": False, "rule": None, "reason": None}


ORDER_RE = re.compile(r"[A-Z]\d{4}")


def handle_ticket(session: Session, text: str) -> dict:
    """处理一张工单，返回完整轨迹。"""
    trace = {"ticket_id": session.ticket_id, "input": text}
    cls = classify(text)
    trace["classification"] = cls
    kb = retrieve(text, top_k=CONFIG["kb_top_k"])
    trace["knowledge"] = [{"id": k["id"], "score": k["score"]} for k in kb]
    tool_results = []
    for oid in ORDER_RE.findall(text):
        res = query_order(oid)
        tool_results.append({"tool": "query_order", "result": res})
        if res.get("ok") and res.get("tracking"):
            tool_results.append({"tool": "query_tracking",
                                 "result": query_tracking(res["tracking"])})
    trace["tools"] = tool_results
    gate = check_handoff(text, cls)
    trace["handoff"] = gate
    if gate["handoff"]:
        session.state = "handed_off"
        reply = f"该工单已移交人工处理。原因 {gate['reason']}。"
    else:
        parts = []
        if kb:
            parts.append(kb[0]["body"])
        for tr in tool_results:
            r = tr["result"]
            if tr["tool"] == "query_order" and r.get("ok"):
                parts.append(f"订单 {r['order_id']} 当前状态 {r['status']}。")
            if tr["tool"] == "query_tracking" and r.get("ok"):
                parts.append(f"物流最新进度 {r['events'][-1]}。")
            if not r.get("ok"):
                parts.append("未查到对应的订单记录，请核对订单号后重试。")
        reply = "".join(parts) if parts else "已收到工单，正在核实后回复。"
        session.state = "answered"
    trace["reply"] = reply
    session.add_turn("user", text)
    session.add_turn("assistant", reply)
    return trace


SAMPLE_TICKETS = [
    ("T-001", "仓库扫码枪全线失灵，三个仓发不出货"),
    ("T-002", "订单 A1001 的快递到哪了，几天能到"),
    ("T-003", "买错了想退货，退款多久到账"),
    ("T-004", "订单 A9999 查一下状态"),
    ("T-005", "需要开发票，抬头是公司名称"),
    ("T-006", "这个问题我第三次联系了，还是没解决"),
    ("T-007", "天气不错"),
]


def main() -> None:
    traces = []
    for tid, text in SAMPLE_TICKETS:
        session = Session(ticket_id=tid)
        traces.append(handle_ticket(session, text))
    for t in traces:
        log.info("ticket_done id=%s category=%s handoff=%s",
                 t["ticket_id"], t["classification"]["category"], t["handoff"]["handoff"])
        print(json.dumps(t, ensure_ascii=False))
    answered = sum(1 for t in traces if not t["handoff"]["handoff"])
    print(f"SUMMARY total={len(traces)} answered={answered} handed_off={len(traces) - answered}")


if __name__ == "__main__":
    main()
