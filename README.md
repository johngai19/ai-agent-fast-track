# 配套仓库本地镜像（只放索引与留痕，不放代码正本与凭据）

- 代码正本：ccbox（pcr6800h）`~/tutorial-book-code/`（已 git init）
- 施工方式：2026-12-02 Lily 经 SSH 手工施工（代码量小，未用 Claude Code），运行全在 ccbox 真实执行
- 环境：Python 3.12.3（ccbox 实测）；仅标准库，无第三方依赖

## 文件清单（ccbox 正本）

- README.md、requirements.txt、.gitignore（含 .env）
- ch01/minimal_loop.py、ch01/run_demos.py
- ch02/access_layer.py、ch02/mock_server.py、ch02/test_switch.py、ch02/run_real_demo.py
- runs/ch01/{normal,soldout,stuck_timeout,stuck_no_progress}.log
- runs/ch02/switch.log、runs/ch02/real-lfm3.log、runs/ch02/ollama-upgrade-20261202.log、runs/probe-20261202.log

## 运行留痕索引（2026-12-02，ccbox）

| 场景 | 退出码 | 关键结果 |
|---|---|---|
| ch01 normal | 0 | 订票完成 ORD-0001；steps=4，模拟 tokens=251 |
| ch01 soldout | 0 | CA1236 售罄后改订 CA1234 完成；steps=5，模拟 tokens=337 |
| ch01 stuck_timeout | 0（演示器期望达成） | RuntimeError 耗尽 max_steps=8；模拟 tokens=268 |
| ch01 stuck_no_progress | 0（演示器期望达成） | NoProgressError 第 4 步中断（对比 timeout 的 8 步/268 tokens，本场景 4 步/110 tokens）；练习 1 对照成立 |
| ch02 switch | 0 | 同一接入层仅改 MODEL_BASE_URL/MODEL_NAME 即在 local-mock 与 cloud-mock 间切换，两例 PASS |
| ch02 real-lfm3 | 0 | 真实后端往返 PASS：lfm3:1.7b（用户级 Ollama 0.40.19，127.0.0.1:11435）原生结构化 tool_calls、参数合 schema、回喂后答复正确引用 CA1234 并滤除超时段航班；2 步，prompt 650＋completion 426 tokens，总延迟 18.28s（CPU 推理） |
| ch02 real-cloud-deepseek | 0 | Ollama Cloud 对照往返 PASS（2026-12-02 23:15，git f425897）：deepseek-v4.1-flash 四项判定全过；2 步，prompt 1033＋completion 287 tokens，总延迟 2.55s；答复表格呈现并正确滤除超时段航班 |
| ch02 real-cloud-gemma | 0 | Ollama Cloud 对照往返 PASS（同上日志）：gemma4:31b（Gemma 4 31B）四项判定全过；2 步，prompt 543＋completion 171 tokens，总延迟 1.43s。在册核查：账户模型清单 25 个，deepseek-v4.1-flash 与 gemma4:31b 均在册 |

本地 `runs/` 为上述日志的回拉副本。

## 探活结论（runs/probe-20261202.log）

- Ollama：系统服务仍 0.22.1（ccbox 无免密 sudo，未动）；2026-12-02 已另装用户级 **0.40.19**（~/ollama-0.40.19/，OLLAMA_HOST=127.0.0.1:11435、独立模型目录），与锁定口径 v0.40.19 一致；**lfm3:1.7b 已拉取**（1.1 GB，Q4_K_M，ID b36a103fe2f8）并完成真实工具调用往返实测 PASS，原阻塞解除。升级留痕 runs/ch02/ollama-upgrade-20261202.log。
- 舰队网关：http://llm.home.johngai.com:30400 可达，无凭据探活回 401（符合预期）；本轮未用任何凭据、未产生云端调用。
