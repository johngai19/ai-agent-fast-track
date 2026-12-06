"""第 2 章原型配套：OpenAI 兼容 mock 后端（标准库实现）。

用途：在没有 Ollama／网关的环境里验证统一接入层的切换逻辑。
启动：python3 mock_server.py --port 18001 --tag local-mock
它只实现 POST /chat/completions，返回带后端标签的罐头回复，
并在回复里回显请求中的 model 名，供 test_switch.py 断言。
"""
from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, HTTPServer


def make_handler(tag: str):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802 - http.server naming
            if self.path != "/chat/completions":
                self.send_response(404)
                self.end_headers()
                return
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length) or b"{}")
            model = body.get("model", "?")
            content = f"[{tag}] mock reply for model={model}"
            resp = {"id": "chatcmpl-mock", "object": "chat.completion",
                    "choices": [{"index": 0,
                                 "message": {"role": "assistant",
                                             "content": content},
                                 "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 0, "completion_tokens": 0,
                              "total_tokens": 0}}
            data = json.dumps(resp).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):  # 静默
            pass

    return Handler


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--tag", required=True)
    args = ap.parse_args()
    HTTPServer(("127.0.0.1", args.port), make_handler(args.tag)).serve_forever()


if __name__ == "__main__":
    main()
