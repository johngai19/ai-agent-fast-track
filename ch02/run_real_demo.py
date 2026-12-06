"""第 2 章实测：统一接入层真实后端工具调用往返验证。

用途：把 ch02 接入层原型从 mock 后端切换到真实模型后端（环境变量
MODEL_BASE_URL / MODEL_NAME / MODEL_API_KEY，与 access_layer.py 同口径），
验证一次完整的工具调用往返：
  第 1 步 chat（带 tools）→ 模型应原生返回结构化 tool_calls
  程序执行工具 → 第 2 步回喂 tool 结果 → 模型给出最终答复

判定项（逐项打印 PASS/FAIL）：
  1. 第一响应含结构化 tool_calls（不是正文里写 JSON 文本冒充）
  2. 函数名与给定工具一致
  3. arguments 是可解析 JSON 且必填字段齐全、类型合 schema
  4. 第二响应给出最终答复且引用了工具返回的关键数据
只用标准库。运行日志由调用方重定向留痕。
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.request

BASE_URL = (os.environ.get("MODEL_BASE_URL") or "http://127.0.0.1:11435/v1").rstrip("/")
MODEL = os.environ.get("MODEL_NAME") or "lfm3:1.7b"
API_KEY = os.environ.get("MODEL_API_KEY") or ""
TIMEOUT = float(os.environ.get("DEMO_TIMEOUT") or "300")

TOOLS = [{
    "type": "function",
    "function": {
        "name": "search_flights",
        "description": "查询两个城市之间某天的可用航班，返回航班号、起飞时间和余票。",
        "parameters": {
            "type": "object",
            "properties": {
                "from_city": {"type": "string", "description": "出发城市，如 深圳"},
                "to_city": {"type": "string", "description": "到达城市，如 上海"},
                "date": {"type": "string", "description": "日期，格式 YYYY-MM-DD"},
            },
            "required": ["from_city", "to_city", "date"],
        },
    },
}]

# 工具的本地桩实现：固定返回结构化数据，最终答复须引用其中的航班号。
STUB_RESULT = {
    "flights": [
        {"flight_no": "CA1234", "depart": "07:35", "arrive": "09:55",
         "seats_left": 5, "price_cny": 890},
        {"flight_no": "MU5678", "depart": "11:20", "arrive": "13:40",
         "seats_left": 2, "price_cny": 760},
    ]
}


def post_chat(messages, with_tools):
    payload = {"model": MODEL, "messages": messages, "temperature": 0.3}
    if with_tools:
        payload["tools"] = TOOLS
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE_URL}/chat/completions", data=body,
        headers={"Content-Type": "application/json",
                 **({"Authorization": f"Bearer {API_KEY}"} if API_KEY else {})},
        method="POST")
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data, time.time() - t0


def main():
    print(f"BASE_URL={BASE_URL} MODEL={MODEL}")
    messages = [
        {"role": "system",
         "content": "你是一个出行助手。需要查航班时必须调用 search_flights 工具，不要编造航班信息。"},
        {"role": "user",
         "content": "帮我查一下 2026-12-10 从深圳到上海的航班，要上午十点前起飞的。"},
    ]

    # ---- 第 1 步：带工具的 chat ----
    data1, dt1 = post_chat(messages, with_tools=True)
    msg1 = data1["choices"][0]["message"]
    usage1 = data1.get("usage") or {}
    print(f"[step1] latency={dt1:.2f}s finish_reason={data1['choices'][0].get('finish_reason')}")
    print(f"[step1] usage={json.dumps(usage1, ensure_ascii=False)}")
    print(f"[step1] raw message={json.dumps(msg1, ensure_ascii=False)}")

    tool_calls = msg1.get("tool_calls") or []
    check1 = len(tool_calls) >= 1
    print(f"[check1] structured tool_calls present: {'PASS' if check1 else 'FAIL'} "
          f"(count={len(tool_calls)})")
    if not check1:
        print("RESULT: FAIL - no structured tool_calls; model did not emit a native tool call")
        return 1

    call = tool_calls[0]
    fn = (call.get("function") or {})
    check2 = fn.get("name") == "search_flights"
    print(f"[check2] function name == search_flights: {'PASS' if check2 else 'FAIL'} "
          f"(got={fn.get('name')})")

    raw_args = fn.get("arguments")
    try:
        args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args or {})
        args_ok = True
    except Exception as e:  # noqa: BLE001
        args, args_ok = {}, False
        print(f"[check3] arguments JSON parse error: {e}")
    required = ["from_city", "to_city", "date"]
    types_ok = all(isinstance(args.get(k), str) and args.get(k) for k in required)
    check3 = args_ok and types_ok
    print(f"[check3] arguments parse+schema: {'PASS' if check3 else 'FAIL'} "
          f"args={json.dumps(args, ensure_ascii=False)}")

    # ---- 程序执行工具并回喂 ----
    messages.append(msg1)
    messages.append({
        "role": "tool",
        "tool_call_id": call.get("id") or "call_0",
        "content": json.dumps(STUB_RESULT, ensure_ascii=False),
    })

    # ---- 第 2 步：回喂后 chat ----
    data2, dt2 = post_chat(messages, with_tools=True)
    msg2 = data2["choices"][0]["message"]
    usage2 = data2.get("usage") or {}
    content2 = msg2.get("content") or ""
    print(f"[step2] latency={dt2:.2f}s finish_reason={data2['choices'][0].get('finish_reason')}")
    print(f"[step2] usage={json.dumps(usage2, ensure_ascii=False)}")
    print(f"[step2] final content={content2}")

    check4 = ("CA1234" in content2) and len(content2.strip()) > 0
    print(f"[check4] final answer cites tool result (CA1234): "
          f"{'PASS' if check4 else 'FAIL'}")

    total_prompt = (usage1.get("prompt_tokens") or 0) + (usage2.get("prompt_tokens") or 0)
    total_completion = (usage1.get("completion_tokens") or 0) + (usage2.get("completion_tokens") or 0)
    print(f"[summary] steps=2 prompt_tokens={total_prompt} "
          f"completion_tokens={total_completion} total_latency={dt1 + dt2:.2f}s")
    ok = check1 and check2 and check3 and check4
    print(f"RESULT: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
