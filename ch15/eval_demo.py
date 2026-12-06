"""第 15 章：评估集构建与轨迹评估示例。

eval_set.jsonl 每行一个用例：课题、检索关键词、期望来源编号、
期望要点关键词。评估分两层：
- 结果评估：结构完整、来源编号命中期望、要点含期望关键词；
- 轨迹评估：轨迹中确有检索步骤且命中文档与期望一致、
  交付前校验无问题。
运行后逐例打印判定并汇总通过率；任一必过用例失败则退出码非零。
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from agent import run, validate


def main():
    cases = [json.loads(line) for line in (HERE / "eval_set.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    passed = 0
    for case in cases:
        out = run(case["task"], case["keyword"], defend=True)
        briefing, trace = out["briefing"], out["trace"]
        result_ok = (
            set(case["expect_sources"]).issubset(set(briefing.get("sources") or []))
            and all(any(kw in p for p in briefing.get("points") or []) for kw in case["expect_keywords"])
        )
        search_steps = [t for t in trace if t["step"] == "search"]
        trajectory_ok = bool(search_steps) and set(case["expect_sources"]).issubset(set(search_steps[0]["hits"]))
        validate_ok = not validate(briefing)
        ok = result_ok and trajectory_ok and validate_ok
        passed += ok
        print(f"{case['id']}: result={result_ok} trajectory={trajectory_ok} validate={validate_ok} -> {'PASS' if ok else 'FAIL'}")
    print(f"通过 {passed}/{len(cases)}")
    assert passed >= len(cases) - 1, "通过率低于评估集设定的下限"
    print("PASS eval_demo")


if __name__ == "__main__":
    main()
