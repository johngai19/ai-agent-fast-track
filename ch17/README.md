# 第 17 章 智能客服工单处理系统

运行环境 Python 3.12，无第三方依赖。配置经环境变量注入，见 ticket_system.py 的 CONFIG 一节（TS_CONFIDENCE_FLOOR、TS_KB_TOP_K、TS_ENV）。运行 python3 ticket_system.py，标准输出为逐工单轨迹与汇总行，日志为结构化 JSON 行。评估见 eval_tickets.py，通过标准写在文件末尾的门禁判定中。
