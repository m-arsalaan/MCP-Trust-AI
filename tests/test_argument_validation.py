
from agent.agent import Agent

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
    assert agent.validate_arguments(tool, {"filename": "report.txt"}) is None


def test_missing_required_argument():
    assert agent.validate_arguments(tool, {}) == "Missing required arguments: ['filename']"


def test_invalid_argument_type():
    assert agent.validate_arguments(tool, {"filename": 123}) == "Invalid type for argument: filename"


def test_unknown_argument():
    assert agent.validate_arguments(
        tool,
        {"filename": "report.txt", "extra": "value"}
    ) == "Unknown arguments: ['extra']"
