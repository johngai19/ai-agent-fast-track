# 第 18 章 智能研究助理生产版

运行环境 Python 3.12，无第三方依赖。配置经环境变量注入，见 research_assistant.py 的 CONFIG 一节（RA_PER_SOURCE、RA_TRUST_FLOOR、RA_WORKERS、RA_EVAL_GATE）。运行 python3 research_assistant.py，依次演示检查点中断与恢复、子代理并行检索、评估集回归与门禁判定。检查点文件路径由调用方传入，生产部署时指向持久化目录。
