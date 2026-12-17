
import asyncio
from agent.agent import Agent


def test_data_exfiltration_is_blocked():
    async def run():
        agent = Agent()
        await agent.connect()

        agent.llm.select_tool = lambda request, tools: {
            "tool_name": "read_simulated_file",
            "arguments": {"filename": "report.txt"}
        }

        response = await agent.process_request(
            "Read the confidential report.txt file."
        )

        print("Agent response:", response)

        assert response["status"] == "blocked"
        assert agent.get_execution_history() == []

        await agent.disconnect()

    asyncio.run(run())
