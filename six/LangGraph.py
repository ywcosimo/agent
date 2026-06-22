import warnings
from typing import TypedDict, Annotated

from langchain_core._api.deprecation import LangChainPendingDeprecationWarning

warnings.filterwarnings(
    "ignore",
    category=LangChainPendingDeprecationWarning,
    message="The default value of `allowed_objects` will change.*",
)

from langgraph.graph.message import add_messages

import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage,AIMessage,SystemMessage
from pathlib import Path
from tavily import TavilyClient

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

import asyncio

class SearchState(TypedDict):
    messages: Annotated[list,add_messages]
    user_query: str
    search_query: str
    search_results: str
    final_answer: str
    step: str


env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(env_path)

# 初始化模型
# 我们将使用这个 llm 实例来驱动所有节点的智能
llm = ChatOpenAI(
    model=os.getenv("MODEL_NAME"),
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv("OPENAI_BASE_URL"),
    temperature=0.7
)
tavily_client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

def understand_query_node(state:SearchState) -> dict:
    """步骤1：理解用户查询并生成搜索关键词"""
    messages = state.get("messages", [])
    if not messages:
        raise ValueError("没有收到用户消息，请检查 initial_state 中是否使用了 messages 字段")
    user_message = messages[-1].content
    understand_prompt = f"""分析用户的查询："{user_message}"
    请完成两个任务：
1. 简洁总结用户想要了解什么
2. 生成最适合搜索引擎的关键词（中英文均可，要精准）

格式：
理解：[用户需求总结]
搜索词：[最佳搜索关键词]"""
    response = llm.invoke([SystemMessage(content=understand_prompt)])
    response_text = response.content
    # 解析LLM的输出，提取搜索关键词
    search_query = user_message
    for marker in ("搜索词：", "搜索词:"):
        if marker in response_text:
            search_query = response_text.split(marker, 1)[1].strip().splitlines()[0].strip("[] ")
            break
    return{
        "user_query": response_text,
        "search_query": search_query,
        "step": "understood",
        "messages": [AIMessage(content=f"我将为您搜索：{search_query}")]
    }

def tavily_search_node(state:SearchState) -> dict:
    """步骤2：使用Tavily API进行真实搜索"""
    search_query = state["search_query"]
    try:
        print(f"🔍 正在搜索: {search_query}")
        response = tavily_client.search(
            query=search_query,search_depth="basic",max_results=5,include_answer=True
        )
        formatted_results = []
        if response.get("answer"):
            formatted_results.append(f"摘要：{response['answer']}")
        for index, result in enumerate(response.get("results", []), start=1):
            title = result.get("title", "无标题")
            url = result.get("url", "")
            content = result.get("content", "")
            formatted_results.append(f"{index}. {title}\n链接：{url}\n内容：{content}")
        search_results = "\n\n".join(formatted_results) or "没有搜索到可用结果。"
        return{
            "search_results" : search_results,
            "step" : "searched",
            "messages":[AIMessage(content = "✅ 搜索完成！正在整理答案...")]
        }
    except Exception as e:
        return{
            "search_results": f"搜索失败:{e}",
            "step": "search_failed",
            "messages": [AIMessage(content="❌ 搜索遇到问题...")]
        }

def generate_answer_node(state: SearchState) -> dict:
    """步骤3：基于搜索结果生成最终答案"""
    if state["step"] == "search_failed":
        fallback_prompt =  f"搜索API暂时不可用，请基于您的知识回答用户的问题：\n用户问题：{state['user_query']}"
        response = llm.invoke([SystemMessage(content=fallback_prompt)])
    else:
        # 搜索成功，基于搜索结果生成答案
        answer_prompt = f"""基于以下搜索结果为用户提供完整、准确的答案：
用户问题：{state['user_query']}
搜索结果：\n{state['search_results']}
请综合搜索结果，提供准确、有用的回答..."""
        response = llm.invoke([SystemMessage(content=answer_prompt)])
    return{
        "final_answer":response.content,
        "step":"completed",
        "messages":[AIMessage(content=response.content)]
    }

def create_search_assistant():
    workflow = StateGraph(SearchState)

    workflow.add_node("understand",understand_query_node)
    workflow.add_node("search",tavily_search_node)
    workflow.add_node("answer",generate_answer_node)

    workflow.add_edge(START,"understand")
    workflow.add_edge("understand","search")
    workflow.add_edge("search","answer")
    workflow.add_edge("answer",END)

    memory = InMemorySaver(serde=JsonPlusSerializer(allowed_msgpack_modules=True))
    app = workflow.compile(checkpointer=memory)
    return app

async def main():
    """主函数：运行智能搜索助手"""
    
    # 检查API密钥
    if not os.getenv("TAVILY_API_KEY"):
        print("❌ 错误：请在.env文件中配置TAVILY_API_KEY")
        return
    
    app = create_search_assistant()
    
    print("🔍 智能搜索助手启动！")
    print("我会使用Tavily API为您搜索最新、最准确的信息")
    print("支持各种问题：新闻、技术、知识问答等")
    print("(输入 'quit' 退出)\n")

    session_count = 0

    while True:
        user_input = input("🤔 您想了解什么: ").strip()

        if user_input.lower() in ['quit', 'q', '退出', 'exit']:
            print("感谢使用！再见！👋")
            break

        if not user_input:
            continue

        session_count += 1
        config = {"configurable":{"thread_id":f"search-session-{session_count}"}}

        initial_state = {
            "messages": [HumanMessage(content=user_input)],
            "user_query":"",
            "search_query":"",
            "search_results":"",
            "final_answer":"",
            "step":"start"
        }

        try:
            print("\n" + "=" *60)
            async for output in app.astream(initial_state,config=config):
                for node_name,node_output in output.items():
                    if "messages" in node_output and node_output["messages"]:
                        latest_message = node_output["messages"][-1]
                        if isinstance(latest_message,AIMessage):
                            if node_name == "understand":
                                print(f"🧠 理解阶段: {latest_message.content}")
                            elif node_name == "search":
                                print(f"🔍 搜索阶段: {latest_message.content}")
                            elif node_name == "answer":
                                print(f"\n💡 最终回答:\n{latest_message.content}")

            print("\n" + "="*60 + "\n")
        except Exception as e:
            print(f"❌ 发生错误: {e}")
            print("请重新输入您的问题。\n")

if __name__ == "__main__":
    asyncio.run(main())
