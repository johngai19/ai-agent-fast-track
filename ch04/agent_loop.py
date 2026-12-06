"""第 4 章：带校验、错误回喂与确认的工具循环。

模型经第 2 章统一接入层的环境变量口径访问（MODEL_BASE_URL /
MODEL_NAME / MODEL_API_KEY）。循环本身只负责四件事：发送消息与
工具清单、接收提议、经注册表执行、把结果（含错误）回喂。
"""
from __future__ import annotations

import json
import os
import urllib.request


class ModelClient:
    def __init__(self, base_url=None, model=None, api_key=None, timeout=120.0):
        self.base_url = (base_url or os.environ.get("MODEL_BASE_URL")
                         or "http://localhost:11434/v1").rstrip("/")
        self.model = model or os.environ.get("MODEL_NAME") or "lfm3:1.7b"
        self.api_key = api_key or os.environ.get("MODEL_API_KEY") or ""
        self.timeout = timeout

    def chat(self, messages, tools, temperature=0.3):
        payload = json.dumps({"model": self.model, "messages": messages,
                              "tools": tools,
                              "temperature": temperature}).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions", data=payload,
            headers={"Content-Type": "application/json",
                     **({"Authorization": f"Bearer {self.api_key}"}
                        if self.api_key else {})},
            method="POST")
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]


def run_loop(client, registry, messages, confirm=None, max_steps=8,
             log=print):
    """运行工具循环，返回最终文本答复。confirm 透传给注册表。"""
    tools = registry.openai_tools()
    for step in range(1, max_steps + 1):
        message = client.chat(messages, tools)
        messages.append(message)
        calls = message.get("tool_calls") or []
        if not calls:
            log(f"step {step}: final answer")
            return message.get("content") or ""
        for call in calls:
            fn = call["function"]
            log(f"step {step}: propose {fn['name']} args={fn['arguments']}")
            outcome = registry.execute(fn["name"], fn["arguments"],
                                       confirm=confirm)
            log(f"step {step}: result ok={outcome['ok']} "
                f"{json.dumps(outcome, ensure_ascii=False)[:300]}")
            messages.append({
                "role": "tool",
                "tool_call_id": call.get("id", ""),
                "content": json.dumps(outcome, ensure_ascii=False),
            })
    raise RuntimeError(f"步数上限 {max_steps} 耗尽，任务未完成")
