"""第 6 章：提示模板。ChatPromptTemplate 把系统提示、历史占位与
用户输入组装成消息列表，变量在 invoke 时填充。
运行：python prompt_demo.py
"""
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from model import get_model

TEMPLATE = ChatPromptTemplate.from_messages([
    ("system", "你是一个研究助理。课题是{topic}，范围是{scope}。"
               "回答只依据给定资料与对话历史，资料不足时明确说明。"),
    MessagesPlaceholder("history"),
    ("human", "{question}"),
])


def main():
    prompt = TEMPLATE.invoke({
        "topic": "低空经济政策", "scope": "深圳与香港",
        "history": [
            {"role": "user", "content": "先确认课题范围。"},
            {"role": "assistant", "content": "已确认：低空经济政策，深圳与香港。"},
        ],
        "question": "用一句话复述课题与范围。",
    })
    for msg in prompt.messages:
        print(type(msg).__name__, str(msg.content)[:80])
    answer = get_model().invoke(prompt.messages)
    print("answer:", str(answer.content)[:200])
    assert "低空经济" in str(answer.content)
    print("PROMPT PASS")


if __name__ == "__main__":
    main()
