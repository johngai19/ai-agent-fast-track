"""第 4 章演示工具集：研究助理的四个工具。

search_flights 的 Schema 与第 1 章骨架对齐（from / to / date /
latest_departure）。delete_file 与 send_email 为危险工具。
数据为本地固定数据，工具行为确定，便于判定结果。
"""
from __future__ import annotations

import os

from registry import Registry, Tool

FLIGHTS = [
    {"flight_no": "CA1234", "from": "深圳", "to": "上海",
     "date": "2026-12-10", "depart": "07:35", "arrive": "09:55",
     "seats": 5, "price_cny": 890},
    {"flight_no": "MU5678", "from": "深圳", "to": "上海",
     "date": "2026-12-10", "depart": "11:20", "arrive": "13:40",
     "seats": 9, "price_cny": 760},
]

RATES = {"USD": 0.14, "EUR": 0.13, "JPY": 21.5}


def search_flights(from_city: str, to_city: str, date: str,
                   latest_departure: str | None = None) -> list:
    out = [f for f in FLIGHTS
           if f["from"] == from_city and f["to"] == to_city
           and f["date"] == date]
    if latest_departure:
        out = [f for f in out if f["depart"] <= latest_departure]
    return out


def convert_currency(amount_cny: float, target: str) -> dict:
    if target not in RATES:
        raise ValueError(f"不支持的目标货币 {target}，可选 USD、EUR、JPY")
    return {"amount_cny": amount_cny, "target": target,
            "converted": round(amount_cny * RATES[target], 2)}


def delete_file(path: str) -> dict:
    os.remove(path)
    return {"deleted": path}


def send_email(to: str, subject: str, body: str) -> dict:
    # 演示实现只记录发送意图，不连接真实邮箱
    return {"queued": True, "to": to, "subject": subject}


def build_registry() -> Registry:
    reg = Registry()
    reg.register(Tool(
        name="search_flights",
        description="按出发城市、到达城市、日期查询航班，返回候选航班列表",
        parameters={
            "type": "object",
            "properties": {
                "from_city": {"type": "string", "description": "出发城市"},
                "to_city": {"type": "string", "description": "到达城市"},
                "date": {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$",
                         "description": "日期，YYYY-MM-DD"},
                "latest_departure": {
                    "type": "string",
                    "pattern": r"^([01]\d|2[0-3]):[0-5]\d$",
                    "description": "最晚起飞时间，HH:MM，可选"},
            },
            "required": ["from_city", "to_city", "date"],
            "additionalProperties": False,
        },
        handler=search_flights))
    reg.register(Tool(
        name="convert_currency",
        description="把人民币金额换算为目标货币",
        parameters={
            "type": "object",
            "properties": {
                "amount_cny": {"type": "number", "minimum": 0},
                "target": {"type": "string", "enum": ["USD", "EUR", "JPY"]},
            },
            "required": ["amount_cny", "target"],
            "additionalProperties": False,
        },
        handler=convert_currency))
    reg.register(Tool(
        name="delete_file",
        description="删除指定路径的文件。此操作不可恢复。",
        parameters={
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
            "additionalProperties": False,
        },
        handler=delete_file, dangerous=True))
    reg.register(Tool(
        name="send_email",
        description="向指定收件人发送邮件。",
        parameters={
            "type": "object",
            "properties": {
                "to": {"type": "string"},
                "subject": {"type": "string"},
                "body": {"type": "string"},
            },
            "required": ["to", "subject", "body"],
            "additionalProperties": False,
        },
        handler=send_email, dangerous=True))
    return reg
