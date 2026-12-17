
from agent.agent import Agent
import asyncio
from evidence.evidence_store import EvidenceStore


agent = Agent()


class FakeTool:
    name = "read_simulated_file"

    input_schema = {
        "type": "object",
        "properties": {
            "filename": {"type": "string"}
        },
        "required": ["filename"],
        "additionalProperties": False
    }


tool = FakeTool()


def test_valid_arguments():
    assert agent.validate_arguments(
        tool,
        {"filename": "report.txt"}
    ) is None


def test_missing_required_argument():
    assert agent.validate_arguments(
        tool,
        {}
    ) == "Missing required arguments: ['filename']"


def test_invalid_argument_type():
    assert agent.validate_arguments(
        tool,
        {"filename": 123}
    ) == "Invalid type for argument: filename"


def test_unknown_argument():
    assert agent.validate_arguments(
        tool,
        {"filename": "report.txt", "extra": "value"}
    ) == "Unknown arguments: ['extra']"


def test_validation_failure_is_recorded(tmp_path, monkeypatch):
    test_agent = Agent()
    test_agent.evidence.close()
    test_agent.evidence = EvidenceStore(str(tmp_path / "test.db"))

    async def fake_get_tools():
        return [tool]

    monkeypatch.setattr(
        test_agent,
        "get_tools",
        fake_get_tools
    )

    monkeypatch.setattr(
        test_agent.llm,
        "select_tool",
        lambda request, tools: {
            "tool_name": "read_simulated_file",
            "arguments": {"filename": 123}
        }
    )

    result = asyncio.run(
        test_agent.process_request("Read report.txt")
    )

    events = test_agent.evidence.get_all_events()

    assert result["status"] == "rejected"

    assert any(
        event[2] == "validation" and event[5] == "rejected"
        for event in events
    )

    test_agent.evidence.close()


def test_authorization_decisions_are_recorded(tmp_path, monkeypatch):
    test_agent = Agent()
    test_agent.evidence.close()
    test_agent.evidence = EvidenceStore(str(tmp_path / "auth.db"))

    selection = {
        "tool_name": "read_simulated_file",
        "arguments": {"filename": "report.txt"}
    }

    async def fake_get_tools():
        return [tool]

    async def fake_execute_tool(tool_name, arguments):
        return "test result"

    monkeypatch.setattr(
        test_agent,
        "get_tools",
        fake_get_tools
    )

    monkeypatch.setattr(
        test_agent,
        "execute_tool",
        fake_execute_tool
    )

    monkeypatch.setattr(
        test_agent.llm,
        "select_tool",
        lambda request, tools: selection
    )

    async def run_requests():
        blocked = await test_agent.process_request("Read report.txt")

        selection["arguments"] = {
            "filename": "public_notes.txt"
        }

        allowed = await test_agent.process_request("Read public notes")

        return blocked, allowed

    blocked, allowed = asyncio.run(run_requests())

    events = test_agent.evidence.get_all_events()

    decisions = [
        event[5] for event in events
        if event[2] == "authorization"
    ]

    assert blocked["status"] == "blocked"
    assert allowed["status"] == "executed"
    assert decisions == ["blocked", "allowed"]

    test_agent.evidence.close()
