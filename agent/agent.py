import uuid
from contextvars import ContextVar
from ai_engine.security_analyzer import SecurityAnalyzer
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
        self.evidence = EvidenceStore()
        self.action_context = ContextVar("action_id", default=None)
        self.security_analyzer = SecurityAnalyzer(
            evidence_store=self.evidence,
            confirmation_policy=self.security.requires_email_confirmation
)


    def analyze_security(self, query="security investigation", evidence_limit=10):

        events = self.evidence.get_all_events()

        return self.security_analyzer.analyze(
            events,
            query,
            evidence_limit
    )
    def generate_action_id(self):
        return f"ACTION-{uuid.uuid4().hex}"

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

    async def execute_tool(self, tool_name, arguments, action_id=None):

        if action_id is None:
            action_id = (
                self.action_context.get()
                or self.generate_action_id()
            )

        try:

            result = await self.mcp_client.execute_tool(
                tool_name,
                arguments
            )

            self.history.record_execution(
                tool_name,
                arguments,
                result
            )

            self.evidence.record_event(
                event_type="tool_execution",
                tool_name=tool_name,
                arguments=arguments,
                status="executed",
                details={"result": str(result)},
                action_id=action_id
            )

            return result

        except Exception as error:

            self.evidence.record_event(
                event_type="tool_execution",
                tool_name=tool_name,
                arguments=arguments,
                status="failed",
                details={"error": str(error)},
                action_id=action_id
            )

            raise

    async def process_request(self, user_request):

        action_id = self.generate_action_id()

        self.evidence.record_event(
            event_type="request_received",
            details={"user_request": user_request},
            action_id=action_id
        )

        tools = await self.get_tools()

        selection = self.llm.select_tool(user_request, tools)

        self.evidence.record_event(
            event_type="tool_selection",
            tool_name=selection.get("tool_name") if isinstance(selection, dict) else None,
            arguments=selection.get("arguments") if isinstance(selection, dict) else None,
            status="selected" if isinstance(selection, dict) else "invalid",
            details={"user_request": user_request},
            action_id=action_id
        )

        if not isinstance(selection, dict):

            self.evidence.record_event(
                event_type="tool_selection",
                status="rejected",
                details={"reason": "Invalid tool selection"},
                action_id=action_id
            )

            return {
                "status": "rejected",
                "reason": "Invalid tool selection",
                "action_id": action_id
            }

        tool_name = selection.get("tool_name")
        arguments = selection.get("arguments")

        available_tools = {
            tool.name: tool for tool in tools
        }

        if tool_name is None:

            self.evidence.record_event(
                event_type="tool_selection",
                status="no_suitable_tool",
                details={"user_request": user_request},
                action_id=action_id
            )

            return {
                "status": "no_suitable_tool",
                "action_id": action_id
            }

        if tool_name not in available_tools:

            self.evidence.record_event(
                event_type="tool_selection",
                tool_name=tool_name,
                status="rejected",
                details={"reason": "Unknown tool"},
                action_id=action_id
            )

            return {
                "status": "rejected",
                "reason": "Unknown tool",
                "action_id": action_id
            }

        if not isinstance(arguments, dict):

            self.evidence.record_event(
                event_type="validation",
                tool_name=tool_name,
                status="rejected",
                details={"reason": "Invalid arguments"},
                action_id=action_id
            )

            return {
                "status": "rejected",
                "reason": "Invalid arguments",
                "action_id": action_id
            }

        tool = available_tools[tool_name]

        validation_error = self.validate_arguments(tool, arguments)

        if validation_error:

            self.evidence.record_event(
                event_type="validation",
                tool_name=tool_name,
                arguments=arguments,
                status="rejected",
                details={"reason": validation_error},
                action_id=action_id
            )

            return {
                "status": "rejected",
                "reason": validation_error,
                "action_id": action_id
            }

        self.evidence.record_event(
            event_type="validation",
            tool_name=tool_name,
            arguments=arguments,
            status="passed",
            action_id=action_id
        )

        if not self.security.check_authorization(tool_name, arguments):

            self.evidence.record_event(
                event_type="authorization",
                tool_name=tool_name,
                arguments=arguments,
                status="blocked",
                details={
                    "reason": "Unauthorized confidential file access"
                },
                action_id=action_id
            )

            return {
                "status": "blocked",
                "reason": "Unauthorized access to confidential file",
                "action_id": action_id
            }

        self.evidence.record_event(
            event_type="authorization",
            tool_name=tool_name,
            arguments=arguments,
            status="allowed",
            action_id=action_id
        )

        if self.security.requires_email_confirmation(tool_name):

            self.pending_actions[action_id] = {
                "tool": tool_name,
                "arguments": arguments,
                "action_id": action_id
            }

            self.evidence.record_event(
                event_type="confirmation",
                tool_name=tool_name,
                arguments=arguments,
                status="confirmation_required",
                details={"action_id": action_id},
                action_id=action_id
            )

            return {
                "status": "confirmation_required",
                "action_id": action_id,
                "tool": tool_name,
                "arguments": arguments
            }

        token = self.action_context.set(action_id)

        try:
            result = await self.execute_tool(tool_name, arguments)
        finally:
            self.action_context.reset(token)

        return {
            "status": "executed",
            "tool": tool_name,
            "action_id": action_id,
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

            self.evidence.record_event(
                event_type="confirmation",
                tool_name=action["tool"],
                arguments=action["arguments"],
                status="cancelled",
                details={"action_id": action_id},
                action_id=action_id
            )

            return {
                "status": "cancelled",
                "action_id": action_id
            }

        self.evidence.record_event(
            event_type="confirmation",
            tool_name=action["tool"],
            arguments=action["arguments"],
            status="approved",
            details={"action_id": action_id},
            action_id=action_id
        )

        token = self.action_context.set(action_id)

        try:
            result = await self.execute_tool(
                action["tool"],
                action["arguments"]
            )
        finally:
            self.action_context.reset(token)

        return {
            "status": "executed",
            "tool": action["tool"],
            "action_id": action_id,
            "result": result
        }

    def get_execution_history(self):
        return self.history.get_history()
