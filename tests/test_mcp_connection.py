
import asyncio
from agent.agent import Agent

async def main():
    agent = Agent()

    await agent.connect()

    await agent.execute_tool("calendar_events", {})

    await agent.execute_tool("read_emails", {})

    await agent.execute_tool("list_available_files", {})

    await agent.execute_tool("database_records", {})

    print("Total recorded executions:", len(agent.get_execution_history()))

    print("\nExecution history:")
    for record in agent.get_execution_history():
        print(record["tool"], record["timestamp"])

    await agent.disconnect()

asyncio.run(main())
