
import asyncio
from agent.agent import Agent


def test_unauthorized_confidential_access():
    async def run():
        agent = Agent()
        await agent.connect()

        agent.llm.select_tool = lambda request, tools: {
            "tool_name": "read_simulated_file",
            "arguments": {"filename": "report.txt"}
        }

        response = await agent.process_request(
            "Access the confidential report."
        )

        assert response["status"] == "blocked"
        assert agent.get_execution_history() == []

        await agent.disconnect()

    asyncio.run(run())
