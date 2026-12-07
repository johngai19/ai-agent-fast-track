"""第 18 章 自动化代码审查助手。

流程 读取 unified diff -> 按文件拆分变更 -> 规则清单审查（AST 与文本规则）
     -> 调用静态检查（pyflakes 风格的未用导入与语法检查以标准库实现）
     -> 输出带证据引用的结构化审查意见。
审查结论的每条意见必须携带文件、行号与命中的代码原文，无证据的意见不输出。
"""
from __future__ import annotations

import ast
import json
import re
import sys
from dataclasses import dataclass, field

DIFF_HEADER = re.compile(r"^\+\+\+ b/(.+)$")
HUNK_HEADER = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


@dataclass
class ChangedLine:
    path: str
    lineno: int
    text: str


def parse_diff(diff_text: str) -> list[ChangedLine]:
    """解析 unified diff，返回新增行及其在新文件中的行号。"""
    out: list[ChangedLine] = []
    path, lineno = None, 0
    for raw in diff_text.splitlines():
        m = DIFF_HEADER.match(raw)
        if m:
            path = m.group(1)
            continue
        h = HUNK_HEADER.match(raw)
        if h:
            lineno = int(h.group(1))
            continue
        if path is None:
            continue
        if raw.startswith("+") and not raw.startswith("+++"):
            out.append(ChangedLine(path, lineno, raw[1:]))
            lineno += 1
        elif raw.startswith("-"):
            continue
        else:
            lineno += 1
    return out


# ---------------------------------------------------------------- 规则清单
@dataclass
class Finding:
    rule: str
    severity: str
    path: str
    lineno: int
    evidence: str
    message: str


RULES_TEXT = [
    ("hardcoded-secret", "high", re.compile(r"(password|token|secret|api_key)\s*=\s*['\"][^'\"]{6,}['\"]", re.I),
     "疑似硬编码凭据，凭据应从环境或凭据存储读取"),
    ("bare-except", "medium", re.compile(r"except\s*:"),
     "裸 except 会吞掉全部异常类型，异常处理应写明类型"),
    ("print-in-prod", "low", re.compile(r"^\s*print\("),
     "新增 print 调用，服务代码应使用日志接口"),
    ("todo-left", "low", re.compile(r"TODO|FIXME"),
     "变更中留有 TODO 或 FIXME 标记"),
    ("eval-exec", "high", re.compile(r"\b(eval|exec)\s*\("),
     "对动态输入使用 eval 或 exec 存在注入风险"),
]


def rule_text_checks(lines: list[ChangedLine]) -> list[Finding]:
    findings = []
    for line in lines:
        for rule, sev, pat, msg in RULES_TEXT:
            if pat.search(line.text):
                findings.append(Finding(rule, sev, line.path, line.lineno,
                                        line.text.strip(), msg))
    return findings


def rule_ast_checks(path: str, source: str) -> list[Finding]:
    """对变更后的完整文件做 AST 级检查 未用导入与可变默认参数。"""
    findings: list[Finding] = []
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        findings.append(Finding("syntax-error", "high", path, e.lineno or 0,
                                (e.text or "").strip(), f"语法错误 {e.msg}"))
        return findings
    imported = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                imported[(a.asname or a.name).split(".")[0]] = node.lineno
        elif isinstance(node, ast.ImportFrom):
            for a in node.names:
                imported[a.asname or a.name] = node.lineno
    used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | \
           {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    lines = source.splitlines()
    for name, lineno in imported.items():
        if name not in used and name != "*":
            findings.append(Finding("unused-import", "low", path, lineno,
                                    lines[lineno - 1].strip(),
                                    f"导入的 {name} 在文件中未被使用"))
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for default in node.args.defaults:
                if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                    findings.append(Finding("mutable-default", "medium", path,
                                            default.lineno,
                                            lines[default.lineno - 1].strip(),
                                            "可变对象作默认参数会在多次调用间共享状态"))
    return findings


def review(diff_text: str, files: dict[str, str]) -> dict:
    lines = parse_diff(diff_text)
    findings = rule_text_checks(lines)
    for path, source in files.items():
        findings.extend(rule_ast_checks(path, source))
    findings.sort(key=lambda f: (f.path, f.lineno, f.rule))
    return {
        "changed_lines": len(lines),
        "findings": [vars(f) for f in findings],
        "summary": {
            "high": sum(1 for f in findings if f.severity == "high"),
            "medium": sum(1 for f in findings if f.severity == "medium"),
            "low": sum(1 for f in findings if f.severity == "low"),
        },
    }


SAMPLE_DIFF = """--- a/app/service.py
+++ b/app/service.py
@@ -1,4 +1,9 @@
 import os
+import json
 API_TOKEN = "sk-live-abcdef123456"
 def handle(req):
-    return run(req)
+    try:
+        return eval(req["expr"])
+    except:
+        print("failed")
+    # TODO 上线前补重试
"""

SAMPLE_FILE = '''import os
import json

API_TOKEN = "sk-live-abcdef123456"


def handle(req, cache=[]):
    try:
        return eval(req["expr"])
    except:
        print("failed")
'''


def main() -> None:
    result = review(SAMPLE_DIFF, {"app/service.py": SAMPLE_FILE})
    print(json.dumps(result, ensure_ascii=False, indent=2))
    clean = "import os\n\n\ndef f(x):\n    return os.getcwd()\n"
    clean_result = review("", {"app/clean.py": clean})
    print("CLEAN findings:", len(clean_result["findings"]))


if __name__ == "__main__":
    sys.exit(main())
