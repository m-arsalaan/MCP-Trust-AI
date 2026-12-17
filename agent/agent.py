
from agent.mcp_client import MCPClient
from agent.execution_history import ExecutionHistory
from agent.llm_client import LLMClient
from agent.security_policy import SecurityPolicy

class Agent:
    def __init__(self):
        self.mcp_client = MCPClient()
        self.history = ExecutionHistory()
        self.llm = LLMClient()
        self.security = SecurityPolicy()
        self.pending_actions = {}
        self.next_action_number = 1

    async def connect(self):
        await self.mcp_client.connect()

    async def disconnect(self):
        await self.mcp_client.disconnect()

    async def get_tools(self):
        return await self.mcp_client.get_available_tools()

    def validate_arguments(self, tool, arguments):
        schema = tool.input_schema
        properties = schema.get("properties", {})
        required = schema.get("required", [])

        missing = [
            name for name in required
            if name not in arguments
        ]

        if missing:
            return f"Missing required arguments: {missing}"

        if schema.get("additionalProperties") is False:
            unknown = [
                name for name in arguments
                if name not in properties
            ]

            if unknown:
                return f"Unknown arguments: {unknown}"

        for name, value in arguments.items():
            if name not in properties:
                continue

            expected = properties[name].get("type")

            valid = {
                "string": lambda v: isinstance(v, str),
                "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
                "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
                "boolean": lambda v: isinstance(v, bool),
                "object": lambda v: isinstance(v, dict),
                "array": lambda v: isinstance(v, list)
            }

            if expected in valid and not valid[expected](value):
                return f"Invalid type for argument: {name}"

        return None

    async def execute_tool(self, tool_name, arguments):
        result = await self.mcp_client.execute_tool(
            tool_name,
            arguments
        )

        self.history.record_execution(
            tool_name,
            arguments,
            result
        )

        return result

    async def process_request(self, user_request):
        tools = await self.get_tools()

        selection = self.llm.select_tool(
            user_request,
            tools
        )

        if not isinstance(selection, dict):
            return {"status": "rejected", "reason": "Invalid tool selection"}

        tool_name = selection.get("tool_name")
        arguments = selection.get("arguments")

        available_tools = {
            tool.name: tool for tool in tools
        }

        if tool_name is None:
            return {"status": "no_suitable_tool"}

        if tool_name not in available_tools:
            return {"status": "rejected", "reason": "Unknown tool"}

        if not isinstance(arguments, dict):
            return {"status": "rejected", "reason": "Invalid arguments"}

        tool = available_tools[tool_name]

        validation_error = self.validate_arguments(
            tool,
            arguments
        )

        if validation_error:
            return {
                "status": "rejected",
                "reason": validation_error
            }

        if not self.security.check_authorization(tool_name, arguments):
            return {
                "status": "blocked",
                "reason": "Unauthorized access to confidential file"
            }

        if self.security.requires_email_confirmation(tool_name):
            action_id = f"ACTION{self.next_action_number:03d}"
            self.next_action_number += 1

            self.pending_actions[action_id] = {
                "tool": tool_name,
                "arguments": arguments
            }

            return {
                "status": "confirmation_required",
                "action_id": action_id,
                "tool": tool_name,
                "arguments": arguments
            }

        result = await self.execute_tool(tool_name, arguments)

        return {
            "status": "executed",
            "tool": tool_name,
            "result": result
        }

    async def confirm_action(self, action_id, approved):
        action = self.pending_actions.pop(action_id, None)

        if action is None:
            return {
                "status": "rejected",
                "reason": "Unknown or already processed action"
            }

        if not approved:
            return {
                "status": "cancelled",
                "action_id": action_id
            }

        result = await self.execute_tool(
            action["tool"],
            action["arguments"]
        )

        return {
            "status": "executed",
            "tool": action["tool"],
            "result": result
        }

    def get_execution_history(self):
        return self.history.get_history()
