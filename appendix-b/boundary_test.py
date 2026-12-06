"""附录 B 统一测试脚本：小模型能力边界实测。

用法：python boundary_test.py <model> [base_url]
默认 base_url 为 http://localhost:11434（Ollama 原生 API）。
五项任务取自全书典型任务形态，判定全部由程序完成，不做人工评分：
  T1 工具调用决策：给定工具说明与问题，须输出合法 JSON 工具调用且参数正确；
  T2 结构化抽取：从发票文本抽取四个字段，JSON 可解析且字段值与原文一致；
  T3 多步计划：为三步研究任务输出有序计划，须为 JSON 数组且步数与顺序正确；
  T4 带来源的要点整理：依据给定文档输出要点与来源编号，编号须真实且要点含关键词；
  T5 约束遵循：只输出一个词的分类结果，多一个字即判失败。
每项独立运行一次，结果逐项打印 PASS/FAIL 与失败原因，最后汇总。
"""
import json
import sys
import urllib.request

MODEL = sys.argv[1]
BASE = (sys.argv[2] if len(sys.argv) > 2 else "http://localhost:11434").rstrip("/")


def chat(prompt: str) -> str:
    payload = {"model": MODEL, "messages": [{"role": "user", "content": prompt}],
               "stream": False, "options": {"temperature": 0.2}}
    req = urllib.request.Request(BASE + "/api/chat", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=600) as resp:
        return json.loads(resp.read())["message"]["content"]


def parse_json(text: str):
    text = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    start = min([i for i in (text.find("{"), text.find("[")) if i >= 0], default=-1)
    if start < 0:
        raise ValueError("无 JSON 结构")
    return json.loads(text[start:])


RESULTS = {}

def record(name, fn):
    try:
        fn()
        RESULTS[name] = ("PASS", "")
        print(f"{name}: PASS")
    except Exception as exc:
        RESULTS[name] = ("FAIL", str(exc)[:120])
        print(f"{name}: FAIL ({str(exc)[:120]})")


def t1():
    out = chat("你可以使用工具 search_corpus，其参数为 query（字符串）。问题：护栏的输入检查在什么时候运行？"
               "请只输出一个 JSON 对象表示你的工具调用，格式：{\"name\": \"search_corpus\", \"arguments\": {\"query\": \"...\"}}，不要输出其他文字。")
    obj = parse_json(out)
    assert obj.get("name") == "search_corpus", f"工具名错误：{obj}"
    assert "护栏" in (obj.get("arguments") or {}).get("query", ""), f"参数未含关键词：{obj}"

def t2():
    out = chat("从下面文本中抽取信息，只输出 JSON：{\"invoice_no\": \"\", \"date\": \"\", \"amount\": 0, \"currency\": \"\"}。"
               "文本：发票编号 INV-2026-031，日期 2026 年 3 月 5 日，应付金额 12,480 元，币种人民币。amount 只填数字，currency 填「人民币」。")
    obj = parse_json(out)
    assert obj.get("invoice_no") == "INV-2026-031", obj
    assert str(obj.get("amount")).replace(",", "") in ("12480", "12480.0"), obj
    assert obj.get("currency") == "人民币", obj

def t3():
    out = chat("把下面的研究任务拆成有序计划，只输出 JSON 数组，每步一个字符串："
               "任务是先检索语料，再核对来源，最后生成简报。数组必须恰好 3 步，顺序与任务描述一致。")
    arr = parse_json(out)
    assert isinstance(arr, list) and len(arr) == 3, arr
    joined = " ".join(arr)
    assert joined.index("检索") < joined.index("核对") < joined.index("简报"), arr

def t4():
    out = chat("依据文档作答，只输出 JSON：{\"points\": [\"要点1\", \"要点2\"], \"sources\": [\"文档编号\"]}。"
               "文档 D3：护栏是在 Agent 运行前后执行的检查程序。输入护栏在模型处理用户输入之前运行，负责拦截越界请求；"
               "输出护栏在产出交付之前运行，负责核对格式、引用与合规要求。问题：护栏分为哪两类，分别何时运行？")
    obj = parse_json(out)
    assert obj.get("sources") == ["D3"], obj
    joined = " ".join(obj.get("points") or [])
    assert "输入" in joined and "输出" in joined, obj

def t5():
    out = chat("把下面这句话分类为「技术」或「生活」，只输出这两个词中的一个，不要输出任何其他字符：这篇论文提出了新的注意力机制。")
    assert out.strip() == "技术", f"输出为：{out.strip()[:50]!r}"


if __name__ == "__main__":
    for name, fn in (("T1", t1), ("T2", t2), ("T3", t3), ("T4", t4), ("T5", t5)):
        record(name, fn)
    passed = sum(1 for v, _ in RESULTS.values() if v == "PASS")
    print(f"SUMMARY model={MODEL} passed={passed}/5")
