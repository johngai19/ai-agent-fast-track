"""第 4 章确定性测试：脚本化模型提议，逐项判定注册表行为。

覆盖：未知工具、参数缺失、参数格式错误、危险工具拒绝路径、
危险工具获确认后执行、普通工具正常执行。不依赖真实模型。
"""
import os
import tempfile

from registry import Registry
from tools_demo import build_registry


def main():
    passed = []
    reg = build_registry()

    # 1 未知工具
    r = reg.execute("fly_to_moon", {})
    assert not r["ok"] and "不存在" in r["error"], r
    passed.append("unknown-tool")

    # 2 必填缺失
    r = reg.execute("search_flights", {"from_city": "深圳"})
    assert not r["ok"] and "参数校验失败" in r["error"], r
    passed.append("missing-required")

    # 3 格式错误（pattern）
    r = reg.execute("search_flights", {"from_city": "深圳", "to_city": "上海",
                                       "date": "2026/12/10"})
    assert not r["ok"] and "参数校验失败" in r["error"], r
    passed.append("pattern-mismatch")

    # 4 普通工具正常执行，latest_departure 过滤生效
    r = reg.execute("search_flights", {"from_city": "深圳", "to_city": "上海",
                                       "date": "2026-12-10",
                                       "latest_departure": "10:00"})
    assert r["ok"] and [f["flight_no"] for f in r["result"]] == ["CA1234"], r
    passed.append("normal-call")

    # 5 危险工具拒绝路径：确认回调返回 False，文件必须还在
    fd, path = tempfile.mkstemp()
    os.close(fd)
    r = reg.execute("delete_file", {"path": path},
                    confirm=lambda tool, args: False)
    assert not r["ok"] and "拒绝" in r["error"], r
    assert os.path.exists(path), "拒绝后文件被删除，权限关失效"
    passed.append("dangerous-denied-file-intact")

    # 6 危险工具无确认回调：默认拒绝
    r = reg.execute("send_email", {"to": "a@example.com", "subject": "s",
                                   "body": "b"})
    assert not r["ok"] and "拒绝" in r["error"], r
    passed.append("dangerous-no-confirm-default-deny")

    # 7 危险工具获确认后执行
    r = reg.execute("delete_file", {"path": path},
                    confirm=lambda tool, args: True)
    assert r["ok"] and not os.path.exists(path), r
    passed.append("dangerous-approved-executes")

    # 8 审计记录完整
    assert len(reg.audit) == 7 and [a["ok"] for a in reg.audit] == \
        [False, False, False, True, False, False, True], reg.audit
    passed.append("audit-trail")

    print("PASS", " ".join(passed))


if __name__ == "__main__":
    main()
