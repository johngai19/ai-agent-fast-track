"""第 1 章完整可运行版：最小 Agent 循环（感知-决策-行动-观察）。

与书中 1.5 节骨架的接口约定一致：
  run_agent(goal, model, tools, max_steps=20) -> str
  model.chat(messages, tools=tools.schemas()) -> Reply(.message/.tool_calls/.text)
  tools.execute(name, arguments) -> str（结果以 role=tool 消息回喂，含 tool_call_id）

本文件只用 Python 标准库，离线可跑：演示模型与演示工具均为假实现，
不依赖任何真实 API。token 统计为模拟口径：按上下文文本长度估算
（约 2 字符 ≈ 1 token），只用于练习 1 的相对比较，不是真实计费数。
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field


def estimate_tokens(text: str) -> int:
    """模拟 token 估算：约 2 字符 1 token，至少 1。"""
    return max(1, (len(text) + 1) // 2)


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass
class Reply:
    text: str = ""
    tool_calls: list = field(default_factory=list)

    @property
    def message(self) -> dict:
        msg = {"role": "assistant", "content": self.text}
        if self.tool_calls:
            msg["tool_calls"] = [
                {"id": c.id, "name": c.name, "arguments": c.arguments}
                for c in self.tool_calls
            ]
        return msg


@dataclass
class RunStats:
    steps: int = 0
    input_tokens: int = 0
    output_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


class NoProgressError(RuntimeError):
    """连续多步观察无变化时由无进展检测抛出。"""


class ToolRegistry:
    """工具注册表：schemas() 给模型看定义，execute() 由程序真正执行。"""

    def __init__(self):
        self._tools = {}  # name -> (schema, func)

    def register(self, schema: dict, func):
        self._tools[schema["name"]] = (schema, func)

    def schemas(self) -> list:
        return [s for s, _ in self._tools.values()]

    def execute(self, name: str, arguments: dict) -> str:
        if name not in self._tools:
            return f"错误：未知工具 {name}"
        return self._tools[name][1](**arguments)


def run_agent(goal: str, model, tools, max_steps: int = 20,
              stats: RunStats | None = None,
              no_progress_limit: int | None = None) -> str:
    """最小 Agent 循环：感知-决策-行动-观察（书中 1.5 节骨架的完整版）。

    额外可选参数（不改变书中约定签名的主体）：
      stats：传入 RunStats 对象，跑完后可读步数与模拟 token 消耗；
      no_progress_limit：连续多少步观察完全相同即判定无进展并中断
      （练习 1 用，None 表示不启用）。
    """
    messages = [
        {"role": "system", "content": "你是一个能调用工具完成任务的智能体。"},
        {"role": "user", "content": goal},
    ]
    last_observation, repeat = None, 0
    for step in range(1, max_steps + 1):
        if stats is not None:
            stats.steps = step
            stats.input_tokens += sum(
                estimate_tokens(str(m.get("content", ""))) for m in messages)
        reply = model.chat(messages, tools=tools.schemas())
        if stats is not None:
            stats.output_tokens += estimate_tokens(reply.text or str(
                [c.name for c in reply.tool_calls]))
        messages.append(reply.message)  # reply.message 为与 messages 同构的一条消息
        if not reply.tool_calls:
            # 骨架简化：不再提议行动即直接返回。
            # 生产实现应在此插入完成校验（如核对订单号等凭据真实存在），
            # 校验不过则把缺项作为观察回喂、继续循环，而不是直接返回
            return reply.text
        for call in reply.tool_calls:
            # 此处省略参数校验与异常回喂：校验不过或工具抛错时，
            # 应把错误原因作为观察回喂模型（原理见 1.4），完整版见配套仓库
            result = tools.execute(call.name, call.arguments)
            messages.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": str(result),  # 工具返回非字符串时须先序列化
            })
            if no_progress_limit is not None:
                repeat = repeat + 1 if result == last_observation else 0
                last_observation = result
                if repeat >= no_progress_limit:
                    raise NoProgressError(
                        f"连续 {repeat + 1} 次观察无变化（{result!r}），"
                        f"在第 {step} 步中断")
    # 步数上限触发（不是超时）：终止条件只能由程序侧兜底，见正文第一点
    raise RuntimeError(f"超过最大步数 {max_steps} 仍未完成")


# ---------------- 演示工具（假实现，离线） ----------------

def make_flight_tools(sold_out: set | None = None) -> ToolRegistry:
    """订票演示工具组。sold_out 中的航班号 book_flight 返回「座位不足」。"""
    sold_out = sold_out or set()
    tools = ToolRegistry()
    tools.register(
        {"name": "search_flights",
         "description": "按出发地、目的地、日期查询航班，返回候选列表",
         "parameters": {"type": "object",
                        "properties": {"from": {"type": "string"},
                                       "to": {"type": "string"},
                                       "date": {"type": "string"},
                                       "latest_departure": {"type": "string"}},
                        "required": ["from", "to", "date"]}},
        lambda **kw: ("候选：CA1234（09:15，仅剩全价票）、"
                      "CA1236（09:40，余票充足）、MU5102（09:55）"))
    order_seq = itertools.count(1)

    def book_flight(flight_no: str, passenger: str = "当前用户") -> str:
        if flight_no in sold_out:
            return f"座位不足：{flight_no} 刚刚售罄"
        return f"订票成功：订单号 ORD-{next(order_seq):04d}，航班 {flight_no}"

    tools.register(
        {"name": "book_flight", "description": "为乘客预订指定航班",
         "parameters": {"type": "object",
                        "properties": {"flight_no": {"type": "string"},
                                       "passenger": {"type": "string"}},
                        "required": ["flight_no"]}},
        book_flight)
    tools.register(
        {"name": "send_email", "description": "发送邮件并返回回执",
         "parameters": {"type": "object",
                        "properties": {"to": {"type": "string"},
                                       "subject": {"type": "string"},
                                       "body": {"type": "string"}},
                        "required": ["to", "subject", "body"]}},
        lambda **kw: "发送成功：邮件回执 MSG-0001")
    return tools


def make_stuck_tools() -> ToolRegistry:
    """练习 1 用：poll_status 永远返回同一句「处理中」。"""
    tools = ToolRegistry()
    tools.register(
        {"name": "poll_status", "description": "查询异步任务处理状态",
         "parameters": {"type": "object", "properties": {}}},
        lambda **kw: "处理中")
    return tools


# ---------------- 演示模型（脚本化假模型） ----------------

class FlightDemoModel:
    """按上下文中的工具观察推进订票任务的脚本化模型。

    决策规则（对应书中轨迹表）：先查航班 → 订 CA1236 → 若售罄改订
    CA1234 → 订成后发邮件 → 拿到回执后输出最终答复（含订单号校验）。
    """
    _ids = itertools.count(1)

    def _call(self, name, **arguments):
        return ToolCall(id=f"call-{next(self._ids)}", name=name,
                        arguments=arguments)

    def chat(self, messages, tools=None):
        observed = [m.get("content", "") for m in messages
                    if m.get("role") == "tool"]
        joined = "\n".join(observed)
        if not observed:
            return Reply(tool_calls=[self._call(
                "search_flights", **{"from": "深圳", "to": "上海",
                                      "date": "明天",
                                      "latest_departure": "10:00"})])
        if "订单号" in joined and "回执" in joined:
            import re
            order = re.search(r"ORD-\d+", joined).group(0)
            return Reply(text=f"订票完成：订单号 {order}，行程已发邮箱")
        if "订票成功" in joined:
            return Reply(tool_calls=[self._call(
                "send_email", to="用户邮箱", subject="行程单",
                body="订单与航班详情见正文")])
        if "座位不足" in joined and "CA1236" in joined:
            return Reply(tool_calls=[self._call(
                "book_flight", flight_no="CA1234")])
        if "候选" in joined:
            return Reply(tool_calls=[self._call(
                "book_flight", flight_no="CA1236")])
        return Reply(text="无法推进：缺少预期观察")


class StuckModel:
    """练习 1 用：不管观察是什么，每步都重复调用 poll_status。"""
    _ids = itertools.count(1)

    def chat(self, messages, tools=None):
        return Reply(tool_calls=[ToolCall(
            id=f"call-{next(self._ids)}", name="poll_status", arguments={})])
