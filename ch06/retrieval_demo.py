"""第 6 章：检索接入。文档经嵌入写入内存向量库，封装成工具
交给 Agent：研究助理先检索内部资料，再据检索结果作答。
嵌入端点与聊天端点同走 OpenAI 兼容形状，环境变量口径一致：
EMBED_BASE_URL 默认取 MODEL_BASE_URL，EMBED_MODEL 默认
nomic-embed-text（Ollama 可拉取的嵌入模型）。
运行：python retrieval_demo.py
"""
import os

from langchain.agents import create_agent
from langchain_core.documents import Document
from langchain_core.tools import tool
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_openai import OpenAIEmbeddings

from model import get_model, content_text

DOCS = [
    Document(page_content="公司差旅标准：经济舱适用于航程四小时以内的航班；"
                          "四小时以上可申请商务舱，需部门负责人批准。",
             metadata={"source": "差旅制度"}),
    Document(page_content="研究助理简报规范：简报须含来源清单，每条事实标注"
                          "出处；无法核实的数据写明未核实，不进入结论段。",
             metadata={"source": "简报规范"}),
    Document(page_content="会议室预订：三楼会议室可容纳十二人，投影设备需提前"
                          "一天在行政系统登记。",
             metadata={"source": "行政手册"}),
    Document(page_content="数据口径：涉及金额的对外材料统一折算美元，"
                          "汇率以财务部每月首个工作日发布的内部汇率为准。",
             metadata={"source": "财务口径"}),
]


def main():
    embeddings = OpenAIEmbeddings(
        base_url=os.environ.get("EMBED_BASE_URL")
        or os.environ.get("MODEL_BASE_URL", "http://localhost:11434/v1"),
        model=os.environ.get("EMBED_MODEL", "nomic-embed-text"),
        api_key=os.environ.get("MODEL_API_KEY") or "ollama",
        check_embedding_ctx_length=False,
    )
    store = InMemoryVectorStore.from_documents(DOCS, embeddings)
    retriever = store.as_retriever(search_kwargs={"k": 2})

    @tool
    def search_docs(query: str) -> str:
        """检索公司内部资料，返回与问题最相关的条目原文。"""
        hits = retriever.invoke(query)
        return "\n".join(f"[{d.metadata['source']}] {d.page_content}"
                         for d in hits)

    agent = create_agent(
        get_model(), tools=[search_docs],
        system_prompt="你是一个研究助理。涉及公司制度的问题先用 "
                      "search_docs 检索，只依据检索结果作答并注明出处。")
    result = agent.invoke({"messages": [
        {"role": "user", "content":
         "下周去上海出差，航程三小时，按公司标准订什么舱位？"}]})
    final = content_text(result["messages"][-1].content)
    print("final:", final[:400])
    assert "经济舱" in final, "答复未用上检索到的差旅标准"
    print("RETRIEVAL PASS")


if __name__ == "__main__":
    main()
