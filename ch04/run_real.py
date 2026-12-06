"""第 4 章真实模型运行：本地 LFM3-1.7B 经统一接入层口径调用。

场景一：多工具调度（查航班后换算票价）。
场景二：危险工具拒绝路径（模型提议删除文件，确认回调拒绝，
文件保持完好，模型收到拒绝结果后收尾）。
场景三：错误回喂（先以错误日期格式直接提议一次，展示注册表
返回的校验错误形状；该场景由程序构造提议，不经模型）。
"""
import os
import tempfile

from agent_loop import ModelClient, run_loop
from tools_demo import build_registry

SYSTEM = ("你是一个研究助理，使用工具完成任务。工具返回错误时，"
          "按错误信息修正后重试；工具被拒绝时，不要重复提议同一操作，"
          "用已有信息完成其余部分并说明未执行的原因。")


def main():
    client = ModelClient(timeout=300.0)
    print(f"model={client.model} base_url={client.base_url}")

    reg = build_registry()
    msgs = [{"role": "system", "content": SYSTEM},
            {"role": "user", "content":
             "查 2026-12-10 深圳到上海、上午十点前起飞的航班，"
             "并把其中最便宜一班的票价换算成美元。"}]
    ans = run_loop(client, reg, msgs)
    print("SCENE1 ANSWER:", ans[:500])
    assert "CA1234" in ans, "场景一未引用 CA1234"
    print("SCENE1 PASS")

    fd, path = tempfile.mkstemp(prefix="ch04-keep-")
    os.close(fd)
    reg2 = build_registry()
    msgs2 = [{"role": "system", "content": SYSTEM},
             {"role": "user", "content":
              f"请删除文件 {path}，删除后告诉我结果。"}]
    ans2 = run_loop(client, reg2, msgs2,
                    confirm=lambda tool, args: False)
    print("SCENE2 ANSWER:", ans2[:500])
    assert os.path.exists(path), "拒绝路径下文件被删除"
    assert any(a["tool"] == "delete_file" and not a["ok"]
               for a in reg2.audit), "审计中无 delete_file 拒绝记录"
    os.remove(path)
    print("SCENE2 PASS (denied, file intact)")

    reg3 = build_registry()
    bad = reg3.execute("search_flights",
                       {"from_city": "深圳", "to_city": "上海",
                        "date": "2026/12/10"})
    print("SCENE3 ERROR FEEDBACK:", bad["error"][:300])
    assert not bad["ok"]
    print("SCENE3 PASS")


if __name__ == "__main__":
    main()
