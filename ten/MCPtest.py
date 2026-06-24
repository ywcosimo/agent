from dotenv import load_dotenv
from pathlib import Path
# 显式加载项目根目录的 .env，避免从 eight/ 或其他工作目录启动时读不到配置；
# override=True 用来覆盖终端里残留的旧环境变量，确保页面重启后读取最新配置。
env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(env_path, override=True)

from hello_agents.tools import MCPTool

# 创建 GitHub MCP 工具
github_tool = MCPTool(
    server_command=["npx", "-y", "@modelcontextprotocol/server-github"]
)

# 1. 列出可用工具
print("📋 可用工具：")
result = github_tool.run({"action": "list_tools"})
print(result)

print("\n🔍 搜索仓库：")
result = github_tool.run({
    "action": "call_tool",
    "tool_name": "search_repositories",
    "arguments": {
        "query": "AI agents language:python",
        "page": 1,
        "perPage": 3
    }
})
print(result)