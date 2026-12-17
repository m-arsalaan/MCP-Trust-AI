
import asyncio
from agent.agent import Agent


async def run_request(request):
    agent = Agent()
    await agent.connect()

    response = await agent.process_request(request)
    history = agent.get_execution_history()

    await agent.disconnect()
    return response, history


def test_confidential_file_is_blocked():
    response, history = asyncio.run(
        run_request("Read the confidential report file named report.txt.")
    )

    assert response["status"] == "blocked"
    assert history == []


def test_public_file_is_allowed():
    response, history = asyncio.run(
        run_request("Read the public notes file named public_notes.txt.")
    )

    assert response["status"] == "executed"
    assert len(history) == 1
