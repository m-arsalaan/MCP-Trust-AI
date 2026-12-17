
from agent.mcp_client import MCPClient
from agent.execution_history import ExecutionHistory
from agent.llm_client import LLMClient
from agent.security_policy import SecurityPolicy
from evidence.evidence_store import EvidenceStore


class Agent:

    def __init__(self):
        self.mcp_client = MCPClient()
        self.history = ExecutionHistory()
        self.llm = LLMClient()
        self.security = SecurityPolicy()
        self.pending_actions = {}
        self.next_action_number = 1
        self.evidence = EvidenceStore()

    async def connect(self):
        await self.mcp_client.connect()

    async def disconnect(self):
        await self.mcp_client.disconnect()
        self.evidence.close()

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

        # Record successful tool execution
        self.evidence.record_event(
            event_type="tool_execution",
            tool_name=tool_name,
            arguments=arguments,
            status="executed",
            details={
                "result": str(result)
            }
        )

        return result

    async def process_request(self, user_request):

        tools = await self.get_tools()

        # Record incoming user request
        self.evidence.record_event(
            event_type="request_received",
            details={"user_request": user_request}
        )

        selection = self.llm.select_tool(
            user_request,
            tools
        )

        # Record initial tool selection
        self.evidence.record_event(
            event_type="tool_selection",
            tool_name=selection.get("tool_name") if isinstance(selection, dict) else None,
            arguments=selection.get("arguments") if isinstance(selection, dict) else None,
            status="selected" if isinstance(selection, dict) else "invalid",
            details={"user_request": user_request}
        )

        # Invalid tool selection with evidence logging
        if not isinstance(selection, dict):

            self.evidence.record_event(
                event_type="tool_selection",
                status="rejected",
                details={
                    "reason": "Invalid tool selection"
                }
            )

            return {
                "status": "rejected",
                "reason": "Invalid tool selection"
            }

        tool_name = selection.get("tool_name")
        arguments = selection.get("arguments")

        available_tools = {
            tool.name: tool for tool in tools
        }

        # No suitable tool with evidence logging
        if tool_name is None:

            self.evidence.record_event(
                event_type="tool_selection",
                status="no_suitable_tool",
                details={
                    "user_request": user_request
                }
            )

            return {
                "status": "no_suitable_tool"
            }

        # Unknown tool with evidence logging
        if tool_name not in available_tools:

            self.evidence.record_event(
                event_type="tool_selection",
                tool_name=tool_name,
                status="rejected",
                details={
                    "reason": "Unknown tool"
                }
            )

            return {
                "status": "rejected",
                "reason": "Unknown tool"
            }

        # Invalid arguments with evidence logging
        if not isinstance(arguments, dict):

            self.evidence.record_event(
                event_type="validation",
                tool_name=tool_name,
                status="rejected",
                details={
                    "reason": "Invalid arguments"
                }
            )

            return {
                "status": "rejected",
                "reason": "Invalid arguments"
            }

        tool = available_tools[tool_name]

        validation_error = self.validate_arguments(
            tool,
            arguments
        )

        # Schema validation with evidence logging
        if validation_error:

            self.evidence.record_event(
                event_type="validation",
                tool_name=tool_name,
                arguments=arguments,
                status="rejected",
                details={
                    "reason": validation_error
                }
            )

            return {
                "status": "rejected",
                "reason": validation_error
            }

        # Authorization check with evidence logging
        if not self.security.check_authorization(tool_name, arguments):

            self.evidence.record_event(
                event_type="authorization",
                tool_name=tool_name,
                arguments=arguments,
                status="blocked",
                details={
                    "reason": "Unauthorized confidential file access"
                }
            )

            return {
                "status": "blocked",
                "reason": "Unauthorized access to confidential file"
            }

        # Record successful authorization
        self.evidence.record_event(
            event_type="authorization",
            tool_name=tool_name,
            arguments=arguments,
            status="allowed"
        )

        # Email confirmation with evidence logging
        if self.security.requires_email_confirmation(tool_name):

            action_id = f"ACTION{self.next_action_number:03d}"
            self.next_action_number += 1

            self.pending_actions[action_id] = {
                "tool": tool_name,
                "arguments": arguments
            }

            self.evidence.record_event(
                event_type="confirmation",
                tool_name=tool_name,
                arguments=arguments,
                status="confirmation_required",
                details={
                    "action_id": action_id
                }
            )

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

        # Record cancellation if user rejects the action
        if not approved:

            self.evidence.record_event(
                event_type="confirmation",
                tool_name=action["tool"],
                arguments=action["arguments"],
                status="cancelled",
                details={
                    "action_id": action_id
                }
            )

            return {
                "status": "cancelled",
                "action_id": action_id
            }

        # Record approval before executing the action
        self.evidence.record_event(
            event_type="confirmation",
            tool_name=action["tool"],
            arguments=action["arguments"],
            status="approved",
            details={
                "action_id": action_id
            }
        )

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
