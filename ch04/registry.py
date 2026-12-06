"""第 4 章：工具注册表、参数校验、权限与确认。

设计口径与第 1 章 1.5 节一致：模型只提议，程序才执行。
执行前依次经过三道检查：工具是否存在、参数是否合 Schema、
危险工具是否取得确认。三道检查的失败都以结构化错误回喂，
不抛异常栈给模型。
只依赖标准库与 jsonschema（与第 3 章相同）。
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Callable

from jsonschema import Draft202012Validator


@dataclass
class Tool:
    name: str
    description: str
    parameters: dict            # JSON Schema（对象）
    handler: Callable[..., object]
    dangerous: bool = False     # 危险工具执行前必须取得确认

    def openai_shape(self) -> dict:
        return {"type": "function",
                "function": {"name": self.name,
                             "description": self.description,
                             "parameters": self.parameters}}


@dataclass
class Registry:
    tools: dict = field(default_factory=dict)
    audit: list = field(default_factory=list)   # 每次提议的处置记录

    def register(self, tool: Tool) -> Tool:
        if tool.name in self.tools:
            raise ValueError(f"工具名重复：{tool.name}")
        self.tools[tool.name] = tool
        return tool

    def openai_tools(self) -> list:
        return [t.openai_shape() for t in self.tools.values()]

    def execute(self, name: str, arguments, confirm=None) -> dict:
        """执行一次工具提议。返回 {"ok": bool, ...}，永不抛给调用方。

        confirm 是确认回调：危险工具执行前以 (tool, arguments) 调用，
        返回 True 才放行；缺省（None）时危险工具一律拒绝。
        """
        tool = self.tools.get(name)
        if tool is None:
            return self._done(name, arguments, False,
                              f"工具 {name} 不存在。可用工具："
                              + "、".join(sorted(self.tools)))
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments)
            except json.JSONDecodeError as exc:
                return self._done(name, arguments, False,
                                  f"参数不是合法 JSON：{exc.msg}")
        errors = sorted(Draft202012Validator(tool.parameters)
                        .iter_errors(arguments), key=lambda e: list(e.path))
        if errors:
            detail = "；".join(
                f"{'.'.join(str(p) for p in e.path) or '(根)'}：{e.message}"
                for e in errors)
            return self._done(name, arguments, False,
                              f"参数校验失败：{detail}。请修正后重新提议。")
        if tool.dangerous:
            allowed = bool(confirm(tool, arguments)) if confirm else False
            if not allowed:
                return self._done(name, arguments, False,
                                  "该操作需要人工确认，本次未获确认，已拒绝执行。"
                                  "请改用只读方式完成其余部分，或告知用户等待确认。")
        try:
            result = tool.handler(**arguments)
        except Exception as exc:  # 工具内部错误整理成可读信息回喂
            return self._done(name, arguments, False,
                              f"工具执行失败：{type(exc).__name__}: {exc}")
        return self._done(name, arguments, True, result)

    def _done(self, name, arguments, ok, payload):
        self.audit.append({"tool": name, "arguments": arguments, "ok": ok})
        if ok:
            return {"ok": True, "result": payload}
        return {"ok": False, "error": payload}
