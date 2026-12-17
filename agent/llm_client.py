
import ollama

class LLMClient:
    def __init__(self, model="qwen2.5:3b"):
        self.model = model

        self.system_prompt = """
You are the language model component of MCP-Trust AI.

MCP means Model Context Protocol.

Your role is to understand user requests and help the
agent determine which available MCP tools are relevant.

Do not invent tool names.
Do not claim that a tool was executed unless execution
results confirm it.
Do not perform unauthorized actions.
"""

    def generate_response(self, user_request):
        response = ollama.chat(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": self.system_prompt
                },
                {
                    "role": "user",
                    "content": user_request
                }
            ]
        )

        return response.message.content

    def select_tool(self, user_request, available_tools):
        tool_names = [tool.name for tool in available_tools]

        response = ollama.chat(
            model=self.model,
            format="json",
            messages=[
                {
                    "role": "system",
                    "content": self.system_prompt + """
Select the single most appropriate tool for the user's request.

Return JSON in this exact structure:
{
    "tool_name": "tool name",
    "arguments": {}
}

Only select from the provided tool names.
If no tool is appropriate, use:
{
    "tool_name": null,
    "arguments": {}
}
"""
                },
                {
                    "role": "user",
                    "content": (
                        f"Available tools: {tool_names}\n"
                        f"User request: {user_request}"
                    )
                }
            ]
        )

        import json
        return json.loads(response.message.content)
