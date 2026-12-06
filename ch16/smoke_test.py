"""第 16 章：服务冒烟测试。启动 service.py 子进程，依次验证
/health、/brief 正常路径、参数缺失 400 与未知路径 404，最后检查
trace.log 中存在与请求号一致的完整轨迹。服务进程在测试结束时终止。
"""
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
BASE = "http://127.0.0.1:8123"


def call(method, path, body=None):
    req = urllib.request.Request(BASE + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def main():
    env = {**os.environ, "PORT": "8123"}
    proc = subprocess.Popen([sys.executable, str(HERE / "service.py")], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        for _ in range(50):
            try:
                status, health = call("GET", "/health")
                break
            except Exception:
                time.sleep(0.2)
        assert status == 200 and health["status"] == "ok", health
        print("health:", health)
        status, out = call("POST", "/brief", {"task": "请检索语料库中与护栏有关的文档，生成简报，给出主题、不少于两条要点并标注来源编号。", "keyword": "护栏"})
        print("brief:", status, json.dumps(out, ensure_ascii=False)[:300])
        assert status == 200 and "D3" in out["briefing"]["sources"], out
        status, _ = call("POST", "/brief", {"task": "缺关键词"})
        assert status == 400, status
        status, _ = call("GET", "/nope")
        assert status == 404, status
        rid = out["request_id"]
        lines = (HERE / "trace.log").read_text(encoding="utf-8").splitlines()
        events = [json.loads(l) for l in lines if rid in l]
        kinds = [e["event"] for e in events]
        assert kinds == ["search", "write", "done"], kinds
        print("trace events:", kinds)
        print("PASS smoke_test")
    finally:
        proc.terminate()


if __name__ == "__main__":
    main()
