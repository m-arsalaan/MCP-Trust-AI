
from agent.mcp_client import MCPClient
from agent.execution_history import ExecutionHistory

class Agent:
    def __init__(self):
        self.mcp_client = MCPClient()
        self.history = ExecutionHistory()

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

    def get_execution_history(self):
        return self.history.get_history()
