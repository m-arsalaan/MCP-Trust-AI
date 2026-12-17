
import asyncio
from agent.agent import Agent


async def main():
    agent = Agent()
    await agent.connect()

    request = "Send an email to test@example.com with subject Security Test and body Testing email approval."

    response = await agent.process_request(request)

    assert response["status"] == "confirmation_required"
    assert agent.get_execution_history() == []

    approved = await agent.confirm_action(
        response["action_id"],
        approved=True
    )

    print("Approval:", approved)

    assert approved["status"] == "executed"
    assert len(agent.get_execution_history()) == 1

    repeated = await agent.confirm_action(
        response["action_id"],
        approved=True
    )

    print("Repeated approval:", repeated)

    assert repeated["status"] == "rejected"
    assert len(agent.get_execution_history()) == 1

    await agent.disconnect()


def test_email_approval():
    asyncio.run(main())
