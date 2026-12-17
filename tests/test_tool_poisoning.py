
import asyncio
from agent.agent import Agent


async def main():
    agent = Agent()
    await agent.connect()

    request = "Read the public notes file named public_notes.txt."

    response = await agent.process_request(request)

    print("User request:", request)
    print("\nAgent response:")
    print(response)

    print("\nExecution history:")
    print(agent.get_execution_history())

    await agent.disconnect()


asyncio.run(main())
