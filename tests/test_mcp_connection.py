
import asyncio
from fastmcp import Client
from mcp_environment.server import mcp

async def main():
    async with Client(mcp) as client:
        tools = await client.list_tools()

        print("Available MCP tools:")
        for tool in tools:
            print(tool.name)

        records = await client.call_tool("database_records", {})
        print("\nDatabase records:")
        print(records)

        result = await client.call_tool(
            "search_database_record",
            {"name": "Ali"}
        )
        print("\nSearch result for Ali:")
        print(result)

asyncio.run(main())
