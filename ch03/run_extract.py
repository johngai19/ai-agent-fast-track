"""第 3 章抽取实测运行器：一次运行一个用例，日志格式与 ch01/ch02 一致。

用法：
  python3 run_extract.py --doc resume --mode schema_api
  python3 run_extract.py --doc invoice --mode schema_api
  python3 run_extract.py --doc resume_hard --mode prompt_only
环境变量：MODEL_BASE_URL / MODEL_NAME（MODEL_API_KEY 只在云端需要，
由调用方注入，不写进任何文件与日志）。
"""

import argparse
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from extract import extract          # noqa: E402
from schemas import SCHEMAS          # noqa: E402

DOC_KIND = {"resume": "resume", "resume_hard": "resume", "invoice": "invoice"}


def server_version(base_url):
    root = base_url.rstrip("/")
    if root.endswith("/v1"):
        root = root[:-3]
    try:
        req = urllib.request.Request(f"{root}/api/version")
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8")).get("version", "?")
    except Exception:
        return "(not an Ollama endpoint)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--doc", required=True,
                    choices=["resume", "resume_hard", "invoice"])
    ap.add_argument("--mode", default="schema_api",
                    choices=["schema_api", "json_object", "prompt_only",
                             "native_schema", "native_prompt"])
    ap.add_argument("--max-retries", type=int, default=3)
    args = ap.parse_args()

    base_url = (os.environ.get("MODEL_BASE_URL")
                or "http://localhost:11434/v1")
    model = os.environ.get("MODEL_NAME") or "lfm3:1.7b"
    here = Path(__file__).parent
    doc_text = (here / "fixtures" / f"{args.doc}.txt").read_text("utf-8")
    schema = SCHEMAS[DOC_KIND[args.doc]]

    print(f"== ch03 extraction run: {time.strftime('%Y-%m-%dT%H:%M:%S%z')} ==")
    print(f"BASE_URL={base_url} MODEL={model} server_version="
          f"{server_version(base_url)}")
    print(f"DOC={args.doc} MODE={args.mode} MAX_RETRIES={args.max_retries}")
    result = extract(DOC_KIND[args.doc], doc_text, schema, mode=args.mode,
                     max_retries=args.max_retries)
    total_latency = sum(a["latency"] for a in result["attempts"])
    in_tok = sum((a["usage"] or {}).get("prompt_tokens", 0)
                 for a in result["attempts"])
    out_tok = sum((a["usage"] or {}).get("completion_tokens", 0)
                  for a in result["attempts"])
    print(f"[summary] attempts={len(result['attempts'])} "
          f"total_latency={total_latency:.2f}s prompt_tokens={in_tok} "
          f"completion_tokens={out_tok}")
    if result["ok"]:
        print("RESULT: PASS")
        print("DATA: " + json.dumps(result["data"], ensure_ascii=False))
    else:
        print("RESULT: FAIL (retries exhausted)")
        last = result["attempts"][-1]
        print("LAST_ERRORS: " + " | ".join(last.get("errors", [])))
    print("EXIT_CODE=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
