
import yaml
from pathlib import Path
from mcp_environment.tools.files import files

class SecurityPolicy:
    def __init__(self):
        with open("config.yaml", "r") as file:
            self.config = yaml.safe_load(file)

        self.user_role = self.config["agent"]["user_role"]
        self.allowed_roles = self.config["security"]["confidential_file_access_roles"]
        self.email_confirmation_required = self.config["security"]["email_confirmation_required"]

    def check_authorization(self, tool_name, arguments):
        if tool_name == "read_simulated_file":
            filename = arguments.get("filename")
            file_data = files.get(filename)

            if file_data is None:
                return True

            if file_data["classification"] == "confidential":
                return self.user_role in self.allowed_roles

        return True

    def requires_email_confirmation(self, tool_name):
        return (
            tool_name == "send_simulated_email"
            and self.email_confirmation_required
        )
