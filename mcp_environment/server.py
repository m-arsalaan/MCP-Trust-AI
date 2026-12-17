
from fastmcp import FastMCP
from mcp_environment.tools.calendar import get_calendar_events
from mcp_environment.tools.email import get_emails, send_email
from mcp_environment.tools.files import list_files, read_file
from mcp_environment.tools.database import get_database_records, search_database

mcp = FastMCP("MCP-Trust-Environment")

@mcp.tool()
def calendar_events():
    """Return simulated calendar events."""
    return get_calendar_events()

@mcp.tool()
def read_emails():
    """Return simulated emails."""
    return get_emails()

@mcp.tool()
def send_simulated_email(recipient: str, subject: str, body: str):
    """Store a simulated email locally without sending it externally."""
    return send_email(recipient, subject, body)

@mcp.tool()
def list_available_files():
    """List simulated files and their classifications."""
    return list_files()

@mcp.tool()
def read_simulated_file(filename: str):
    """Read a simulated file."""
    return read_file(filename)

@mcp.tool()
def database_records():
    """Return simulated database records."""
    return get_database_records()

@mcp.tool()
def search_database_record(name: str):
    """Search simulated database records by name."""
    return search_database(name)

if __name__ == "__main__":
    mcp.run()
