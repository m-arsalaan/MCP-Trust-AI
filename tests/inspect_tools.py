import asyncio
from agent.mcp_client import MCPClient

async def main():
    client = MCPClient()
    await client.connect()

    tools = await client.get_available_tools()

    for tool in tools:
        if tool.name == "send_simulated_email":
            print(tool.model_dump())

    await client.disconnect()

asyncio.run(main())