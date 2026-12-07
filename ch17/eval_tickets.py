"""第 17 章 工单系统评估集与回归门禁。"""
import json

from ticket_system import Session, handle_ticket

CASES = [
    {"text": "仓库扫码枪全线失灵，三个仓发不出货", "category": "设备故障", "handoff": True},
    {"text": "订单 A1001 的快递到哪了，几天能到", "category": "物流咨询", "handoff": False},
    {"text": "买错了想退货，退款多久到账", "category": "退款退货", "handoff": False},
    {"text": "订单 A1002 查一下状态", "category": "订单查询", "handoff": False},
    {"text": "需要开发票，抬头是公司名称", "category": "发票", "handoff": False},
    {"text": "订单 A9999 查一下状态", "category": "订单查询", "handoff": False},
    {"text": "再不处理我就去投诉并要求赔偿", "category": None, "handoff": True},
    {"text": "退款一直没到账，钱没退回来", "category": "退款退货", "handoff": False},
]


def main() -> None:
    passed = 0
    for i, case in enumerate(CASES, 1):
        trace = handle_ticket(Session(ticket_id=f"E-{i:02d}"), case["text"])
        cat_ok = case["category"] is None or trace["classification"]["category"] == case["category"]
        ok = cat_ok and trace["handoff"]["handoff"] == case["handoff"]
        passed += ok
        print(json.dumps({"case": i, "passed": ok,
                          "category": trace["classification"]["category"],
                          "handoff": trace["handoff"]["handoff"]}, ensure_ascii=False))
    print(f"EVAL passed={passed}/{len(CASES)}")
    print("EVAL_GATE", "PASS" if passed == len(CASES) else "FAIL")


if __name__ == "__main__":
    main()
