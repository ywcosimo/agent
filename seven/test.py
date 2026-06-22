from hello_agents import SimpleAgent, HelloAgentsLLM
from dotenv import load_dotenv
from pathlib import Path

import os

# 加载环境变量
env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(env_path)

llm = HelloAgentsLLM(  
    provider="auto",
    model=os.getenv("MODEL_NAME"),
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv("OPENAI_BASE_URL"),
    )

agent = SimpleAgent(
    name = "AI助手",
    llm = llm,
    system_prompt="你是一个有用的AI助手"
)

response = agent.run("你好！请介绍一下自己")
print(response)

from hello_agents.tools import CalculatorTool
calculator = CalculatorTool()

# 现在可以使用工具了
response = agent.run("请帮我计算 2 + 3 * 4")
print(response)

# 查看对话历史
print(f"历史消息数: {len(agent.get_history())}")