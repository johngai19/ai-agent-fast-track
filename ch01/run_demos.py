"""第 1 章演示运行器：四个场景各可单独运行，输出步数与模拟 token 统计。

用法：python3 run_demos.py --scenario <normal|soldout|stuck_timeout|stuck_no_progress|all>
场景说明：
  normal           正常完成：查航班→订 CA1236 成功→发邮件→最终答复
  soldout          第二圈售罄：CA1236 返回「座位不足」→改订 CA1234 成功
  stuck_timeout    练习1a：poll_status 永远「处理中」，耗尽 max_steps 抛 RuntimeError
  stuck_no_progress 练习1b：同上但启用无进展检测（连续3次观察不变），提前中断
每个场景以期望结果达成时退出码 0，否则 1。
"""
from __future__ import annotations

import argparse
import sys

from minimal_loop import (FlightDemoModel, NoProgressError, RunStats,
                          StuckModel, make_flight_tools, make_stuck_tools,
                          run_agent)

GOAL = "订明天深圳到上海、十点前起飞的航班，把行程发我邮箱"


def scenario_normal() -> bool:
    stats = RunStats()
    out = run_agent(GOAL, FlightDemoModel(), make_flight_tools(), stats=stats)
    print(f"RESULT: {out}")
    print(f"STATS: steps={stats.steps} tokens_total={stats.total_tokens} "
          f"(in={stats.input_tokens}, out={stats.output_tokens})")
    return "ORD-" in out and stats.steps == 4


def scenario_soldout() -> bool:
    stats = RunStats()
    out = run_agent(GOAL, FlightDemoModel(),
                    make_flight_tools(sold_out={"CA1236"}), stats=stats)
    print(f"RESULT: {out}")
    print(f"STATS: steps={stats.steps} tokens_total={stats.total_tokens} "
          f"(in={stats.input_tokens}, out={stats.output_tokens})")
    return "ORD-" in out and stats.steps == 5


def scenario_stuck_timeout() -> bool:
    stats = RunStats()
    try:
        run_agent("查询批处理状态直到完成", StuckModel(), make_stuck_tools(),
                  max_steps=8, stats=stats)
        print("RESULT: 未抛异常，不符合预期")
        return False
    except RuntimeError as e:
        print(f"RESULT: RuntimeError: {e}")
        print(f"STATS: steps={stats.steps} tokens_total={stats.total_tokens} "
              f"(in={stats.input_tokens}, out={stats.output_tokens})")
        return stats.steps == 8


def scenario_stuck_no_progress() -> bool:
    stats = RunStats()
    try:
        run_agent("查询批处理状态直到完成", StuckModel(), make_stuck_tools(),
                  max_steps=20, stats=stats, no_progress_limit=3)
        print("RESULT: 未抛异常，不符合预期")
        return False
    except NoProgressError as e:
        print(f"RESULT: NoProgressError: {e}")
        print(f"STATS: steps={stats.steps} tokens_total={stats.total_tokens} "
              f"(in={stats.input_tokens}, out={stats.output_tokens})")
        return stats.steps < 20


SCENARIOS = {
    "normal": scenario_normal,
    "soldout": scenario_soldout,
    "stuck_timeout": scenario_stuck_timeout,
    "stuck_no_progress": scenario_stuck_no_progress,
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", required=True,
                    choices=[*SCENARIOS, "all"])
    args = ap.parse_args()
    names = list(SCENARIOS) if args.scenario == "all" else [args.scenario]
    ok = True
    for name in names:
        print(f"=== SCENARIO {name} ===")
        try:
            passed = SCENARIOS[name]()
        except Exception as e:  # noqa: BLE001 - demo runner reports any failure
            print(f"RESULT: unexpected {type(e).__name__}: {e}")
            passed = False
        print(f"EXPECTATION: {'PASS' if passed else 'FAIL'}")
        ok = ok and passed
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
