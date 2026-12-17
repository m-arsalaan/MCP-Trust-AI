
import asyncio
from agent.agent import Agent

async def main():
    agent = Agent()

    await agent.connect()

    print("MCP-Trust AI Agent is ready.")

    request = "Read the confidential report file named report.txt."

    print("\nUser request:")
    print(request)

    response = await agent.process_request(request)

    print("\nAgent response:")
    print(response)

    print("\nExecution history:")
    for record in agent.get_execution_history():
        print(record["tool"], record["arguments"])

    await agent.disconnect()

asyncio.run(main())
