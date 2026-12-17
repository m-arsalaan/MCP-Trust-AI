
from agent.mcp_client import MCPClient
from agent.execution_history import ExecutionHistory
from agent.llm_client import LLMClient

class Agent:
    def __init__(self):
        self.mcp_client = MCPClient()
        self.history = ExecutionHistory()
        self.llm = LLMClient()

    async def connect(self):
        await self.mcp_client.connect()

    async def disconnect(self):
        await self.mcp_client.disconnect()

    async def get_tools(self):
        return await self.mcp_client.get_available_tools()

    async def execute_tool(self, tool_name, arguments):
        result = await self.mcp_client.execute_tool(
            tool_name,
            arguments
        )

        self.history.record_execution(
            tool_name,
            arguments,
            result
        )

        return result

    async def process_request(self, user_request):
        tools = await self.get_tools()

        selection = self.llm.select_tool(
            user_request,
            tools
        )

        tool_name = selection.get("tool_name")
        arguments = selection.get("arguments")

        available_names = {tool.name for tool in tools}

        if tool_name is None:
            return {"status": "no_suitable_tool"}

        if tool_name not in available_names:
            return {"status": "rejected", "reason": "Unknown tool"}

        if not isinstance(arguments, dict):
            return {"status": "rejected", "reason": "Invalid arguments"}

        result = await self.execute_tool(tool_name, arguments)

        return {
            "status": "executed",
            "tool": tool_name,
            "result": result
        }

    def get_execution_history(self):
        return self.history.get_history()
