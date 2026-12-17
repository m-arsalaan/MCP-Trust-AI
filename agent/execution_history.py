
from datetime import datetime

class ExecutionHistory:
    def __init__(self):
        self.records = []

    def record_execution(self, tool_name, arguments, result):
        record = {
            "timestamp": datetime.now().isoformat(),
            "tool": tool_name,
            "arguments": arguments,
            "result": str(result)
        }

        self.records.append(record)
        return record

    def get_history(self):
        return self.records

    def clear_history(self):
        self.records.clear()
