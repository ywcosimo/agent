import os
from tavily import TavilyClient
from pathlib import Path
from dotenv import load_dotenv

def get_attraction(city: str,weather: str) -> str:
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    api_key = os.environ.get("TAVILY_API_KEY")
    if not api_key:
        return "ERROR:DO NOT HAVE TAVILY_API_KEY ENVIRONMENT VARIABLE"
    # 初始化tavily客户端
    tavily = TavilyClient(api_key=api_key)
    query = f"'{city}' 在 '{weather}' 天气下最值得去的旅游景点推荐及理由"
    try:
        res = tavily.search(query=query,search_depth="basic",include_answer=True)
        if res.get("answer"):
            return res["answer"]
        formatted_results = []
        for result in res.get("results",[]):
            formatted_results.append(f"- {result['title']}: {result['content']}")
        if not formatted_results:
            return "抱歉，没有找到相关的旅游景点推荐。"
        return "根据搜索，找到以下信息：\n" + "\n".join(formatted_results)
    except Exception as e:
        return f"错误:执行Tavily搜索时出现问题 -{e}"
    