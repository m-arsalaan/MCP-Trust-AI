
from fastmcp import Client
from mcp_environment.server import mcp

class MCPClient:
    def __init__(self):
        self.client = Client(mcp)

    async def connect(self):
        await self.client.__aenter__()

    async def disconnect(self):
        await self.client.__aexit__(None, None, None)

    async def get_available_tools(self):
        return await self.client.list_tools()

    async def execute_tool(self, tool_name, arguments):
        return await self.client.call_tool(tool_name, arguments)
