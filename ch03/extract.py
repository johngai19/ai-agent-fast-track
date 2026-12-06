"""第 3 章结构化抽取实战：带校验与重试的抽取器。

设计口径（与第 3 章正文一致）：
- 配置只从环境变量读（MODEL_BASE_URL / MODEL_NAME / MODEL_API_KEY），
  与第 2 章接入层同一套口径，本文件不直接依赖 ch02 代码，方便单章复跑；
- 三种约束档位（mode）：
  schema_api  —— response_format 带 json_schema，把 Schema 交给服务端约束；
  json_object —— response_format 只要求 JSON 对象，Schema 写在提示里；
  prompt_only —— 不带 response_format，Schema 与输出要求全写在提示里；
  native_schema / native_prompt —— 同上两档改走 Ollama 原生 /api/chat
  （format 参数约束 + think 关闭），动机见 _chat_native 的注释；
- 每次模型返回都过两道检查：JSON 可解析（语法层）、jsonschema 校验
  （结构层）；发票另过一道程序侧算术核对（语义层）。任一不过，把具体
  错误逐条回喂给模型重试，最多 max_retries 次；重试仍不过，如实返回
  失败与全部尝试记录，不做任何静默修补。
"""

import json
import os
import re
import time
import urllib.request

from jsonschema import Draft202012Validator

SYSTEM_PROMPT = (
    "你是一个信息抽取程序。你的唯一任务是把用户给出的文档内容抽取成 JSON 数据。\n"
    "规则：\n"
    "1. 只输出一个 JSON 对象，不要输出解释、标题或任何其他文字。\n"
    "2. 字段值必须来自原文；原文没有的信息填 null，不得编造。\n"
    "3. 日期统一写成 YYYY-MM-DD 或 YYYY-MM（按字段要求）；金额与年限只写数字，"
    "不带货币符号、单位和千分位逗号。\n"
    "4. 严格遵守给定的 JSON Schema：字段名、类型、必填项以 Schema 为准，"
    "不要输出 Schema 之外的字段。"
)


def _chat(messages, response_format=None, temperature=0.1, timeout=300):
    base_url = (os.environ.get("MODEL_BASE_URL")
                or "http://localhost:11434/v1").rstrip("/")
    model = os.environ.get("MODEL_NAME") or "lfm3:1.7b"
    api_key = os.environ.get("MODEL_API_KEY") or ""
    body = {"model": model, "messages": messages, "temperature": temperature}
    if response_format is not None:
        body["response_format"] = response_format
    req = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json",
                 **({"Authorization": f"Bearer {api_key}"} if api_key else {})},
        method="POST")
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    latency = time.time() - t0
    msg = data["choices"][0]["message"]
    return {
        "content": msg.get("content") or "",
        "latency": latency,
        "finish_reason": data["choices"][0].get("finish_reason"),
        "usage": data.get("usage") or {},
    }


def _chat_native(messages, schema=None, temperature=0.1, timeout=300):
    """Ollama 原生 /api/chat 通道。

    为什么需要第二条通道（实测结论，见 runs/ch03/local-resume-schema_api.log）：
    OpenAI 兼容端点不接受 think 开关，LFM3 的推理内容会吃满 4096 的
    生成窗口，正文 JSON 被截断；原生端点的 think=false 可关推理，
    format 参数即 Ollama 的结构化输出约束。云端走兼容端点不受此限。
    """
    base_url = (os.environ.get("MODEL_BASE_URL")
                or "http://localhost:11434/v1").rstrip("/")
    root = base_url[:-3] if base_url.endswith("/v1") else base_url
    model = os.environ.get("MODEL_NAME") or "lfm3:1.7b"
    body = {"model": model, "messages": messages, "stream": False,
            "think": False, "options": {"temperature": temperature}}
    if schema is not None:
        body["format"] = schema
    req = urllib.request.Request(
        f"{root}/api/chat",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST")
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    latency = time.time() - t0
    return {
        "content": (data.get("message") or {}).get("content") or "",
        "latency": latency,
        "finish_reason": data.get("done_reason"),
        "usage": {"prompt_tokens": data.get("prompt_eval_count", 0),
                  "completion_tokens": data.get("eval_count", 0)},
    }


def _parse_json(text):
    """返回 (obj, note)。模型偶尔会给 JSON 外包代码围栏，剥掉并留痕，
    不做其他修补——字段缺失、类型错误一律交给校验层处理。"""
    t = text.strip()
    note = ""
    m = re.match(r"^```(?:json)?\s*(.*?)\s*```$", t, re.S)
    if m:
        t = m.group(1)
        note = "stripped code fence"
    return json.loads(t), note


def _schema_errors(obj, schema):
    validator = Draft202012Validator(schema)
    errs = []
    for e in sorted(validator.iter_errors(obj), key=lambda e: list(e.path)):
        path = ".".join(str(p) for p in e.path) or "(root)"
        errs.append(f"{path}: {e.message}")
    return errs


def _semantic_errors(doc_kind, obj):
    """语义层核对：Schema 管不了的账，由程序自己算。"""
    errs = []
    if doc_kind == "invoice":
        items_sum = round(sum(i["amount"] for i in obj["items"]), 2)
        if abs(items_sum - obj["subtotal"]) > 0.01:
            errs.append(f"items.amount 合计 {items_sum} 与 subtotal "
                        f"{obj['subtotal']} 不一致")
        total = round(obj["subtotal"] + obj["tax_amount"], 2)
        if abs(total - obj["total_with_tax"]) > 0.01:
            errs.append(f"subtotal + tax_amount = {total} 与 total_with_tax "
                        f"{obj['total_with_tax']} 不一致")
        for i, it in enumerate(obj["items"]):
            expect = round(it["quantity"] * it["unit_price"], 2)
            if abs(expect - it["amount"]) > 0.01:
                errs.append(f"items[{i}] quantity*unit_price = {expect} "
                            f"与 amount {it['amount']} 不一致")
        expect_tax = round(obj["subtotal"] * obj["tax_rate"], 2)
        if abs(expect_tax - obj["tax_amount"]) > 0.01:
            errs.append(f"subtotal*tax_rate = {expect_tax} 与 tax_amount "
                        f"{obj['tax_amount']} 不一致")
    return errs


def extract(doc_kind, doc_text, schema, mode="schema_api", max_retries=3,
            log=print):
    """跑一次完整抽取，返回 dict：ok / data / attempts（逐次留痕）。"""
    schema_json = json.dumps(schema, ensure_ascii=False, indent=2)
    native = mode.startswith("native")
    if mode in ("schema_api", "native_schema"):
        user = f"文档内容：\n{doc_text}"
        response_format = {
            "type": "json_schema",
            "json_schema": {"name": f"{doc_kind}_extraction",
                            "strict": True, "schema": schema},
        }
    else:
        user = (f"按下面的 JSON Schema 抽取文档内容。\n\n"
                f"JSON Schema：\n{schema_json}\n\n文档内容：\n{doc_text}")
        response_format = ({"type": "json_object"}
                           if mode == "json_object" else None)

    messages = [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user}]
    attempts = []
    for n in range(1, max_retries + 2):
        if native:
            r = _chat_native(
                messages,
                schema=schema if mode == "native_schema" else None)
        else:
            r = _chat(messages, response_format=response_format)
        rec = {"attempt": n, "latency": round(r["latency"], 2),
               "finish_reason": r["finish_reason"], "usage": r["usage"],
               "raw_content": r["content"]}
        log(f"[attempt {n}] latency={r['latency']:.2f}s "
            f"finish_reason={r['finish_reason']} usage={r['usage']}")
        try:
            obj, note = _parse_json(r["content"])
            rec["parse"] = "ok" + (f" ({note})" if note else "")
        except json.JSONDecodeError as e:
            rec["parse"] = f"FAIL: {e}"
            rec["errors"] = [f"JSON 语法错误：{e}"]
            attempts.append(rec)
            log(f"[attempt {n}] parse FAIL: {e}")
            messages += [
                {"role": "assistant", "content": r["content"]},
                {"role": "user",
                 "content": f"你上一次的输出不是合法 JSON（{e}）。"
                            f"请只输出一个合法的 JSON 对象，不要输出其他文字。"},
            ]
            continue
        errors = _schema_errors(obj, schema)
        layer = "schema"
        if not errors:
            errors = _semantic_errors(doc_kind, obj)
            layer = "semantic"
        rec["errors"] = errors
        attempts.append(rec)
        if not errors:
            log(f"[attempt {n}] validation PASS (schema + semantic)")
            return {"ok": True, "data": obj, "attempts": attempts}
        log(f"[attempt {n}] validation FAIL ({layer}): "
            + " | ".join(errors))
        feedback = "你上一次的输出未通过校验，具体问题如下：\n" + "\n".join(
            f"- {e}" for e in errors)
        feedback += ("\n请逐条修正后重新输出完整的 JSON 对象。"
                     "字段值必须来自原文，原文没有的信息填 null，不得编造。")
        if layer == "schema":
            feedback += f"\nJSON Schema 如下：\n{schema_json}"
        messages += [{"role": "assistant", "content": r["content"]},
                     {"role": "user", "content": feedback}]
    return {"ok": False, "data": None, "attempts": attempts}
