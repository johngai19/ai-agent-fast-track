"""第 6 章：工具定义。@tool 装饰器把函数签名与 docstring 转成
工具说明，参数用 pydantic 模型约束，与第 4 章手写 Schema 等价。
"""
from pydantic import BaseModel, Field
from langchain_core.tools import tool

FLIGHTS = [
    {"flight_no": "CA1234", "from": "深圳", "to": "上海",
     "date": "2026-12-10", "depart": "07:35", "arrive": "09:55",
     "seats": 5, "price_cny": 890},
    {"flight_no": "MU5678", "from": "深圳", "to": "上海",
     "date": "2026-12-10", "depart": "11:20", "arrive": "13:40",
     "seats": 9, "price_cny": 760},
]


class FlightQuery(BaseModel):
    from_city: str = Field(description="出发城市")
    to_city: str = Field(description="到达城市")
    date: str = Field(description="日期，YYYY-MM-DD",
                      pattern=r"^\d{4}-\d{2}-\d{2}$")
    latest_departure: str | None = Field(
        default=None, description="最晚起飞时间 HH:MM",
        pattern=r"^([01]\d|2[0-3]):[0-5]\d$")


@tool(args_schema=FlightQuery)
def search_flights(from_city: str, to_city: str, date: str,
                   latest_departure: str | None = None) -> list:
    """按出发城市、到达城市、日期查询航班，返回候选航班列表。"""
    return [f for f in FLIGHTS
            if f["from"] == from_city and f["to"] == to_city
            and f["date"] == date
            and (latest_departure is None
                 or f["depart"] <= latest_departure)]


@tool
def convert_currency(amount_cny: float, target: str) -> dict:
    """把人民币金额换算为目标货币，target 可选 USD、EUR、JPY。"""
    rates = {"USD": 0.14, "EUR": 0.13, "JPY": 21.5}
    if target not in rates:
        raise ValueError(f"不支持的目标货币 {target}")
    return {"amount_cny": amount_cny, "target": target,
            "converted": round(amount_cny * rates[target], 2)}
