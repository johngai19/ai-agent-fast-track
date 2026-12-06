"""第 2 章原型验证：同一份接入层代码，只改环境变量即可切换后端。

做法：本机起两个 mock 后端（标签 local-mock / cloud-mock，不同端口），
分别以两组 MODEL_BASE_URL/MODEL_NAME 环境构造 AccessLayer 调用 chat()，
断言回复标签与模型名随环境切换。两个后端都通即 PASS，退出码 0。
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from access_layer import AccessLayer  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PORTS = {"local-mock": 18001, "cloud-mock": 18002}


def wait_ready(port: int, timeout: float = 5.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=1)
            return True
        except Exception:  # noqa: BLE001 - 404 也算服务已起来
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/chat/completions",
                                       timeout=1)
                return True
            except Exception as e:  # noqa: BLE001
                if getattr(e, "code", None) is not None:
                    return True
            time.sleep(0.1)
    return False


def main() -> int:
    procs = []
    try:
        for tag, port in PORTS.items():
            procs.append(subprocess.Popen(
                [sys.executable, os.path.join(HERE, "mock_server.py"),
                 "--port", str(port), "--tag", tag],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        ok = True
        cases = [
            ("local-mock", "lfm3-1.7b"),
            ("cloud-mock", "gateway-demo-model"),
        ]
        for tag, model in cases:
            port = PORTS[tag]
            if not wait_ready(port):
                print(f"CASE {tag}: mock server not ready on {port}")
                ok = False
                continue
            # mock 直接挂在根路径（真实 Ollama/网关则带 /v1 前缀，见 access_layer）
            os.environ["MODEL_BASE_URL"] = f"http://127.0.0.1:{port}"
            os.environ["MODEL_NAME"] = model
            layer = AccessLayer()
            reply = layer.chat([{"role": "user", "content": "你好"}])
            print(f"CASE {tag}: base_url={layer.base_url} model={layer.model} "
                  f"reply={reply}")
            passed = reply.startswith(f"[{tag}]") and model in reply
            print(f"CASE {tag}: {'PASS' if passed else 'FAIL'}")
            ok = ok and passed
        print(f"EXPECTATION: {'PASS' if ok else 'FAIL'}")
        return 0 if ok else 1
    finally:
        for p in procs:
            p.terminate()


if __name__ == "__main__":
    sys.exit(main())
