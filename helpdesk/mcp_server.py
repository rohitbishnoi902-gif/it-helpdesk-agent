"""MCP server that lets an AI app create tickets. It cannot approve them."""
import uuid

from mcp.server.fastmcp import FastMCP

from helpdesk.mock_api import MockTicketAPI
from helpdesk.tools import HelpdeskError
from helpdesk.users import USERS

def submit(api, employee: str, system: str, reason: str, attempts: int = 3) -> str:
    role = USERS.get(employee)
    if role is None:
        return f"Error: unknown employee '{employee}'"
    if not reason.strip():
        return "Error: please give a reason"
    request_id = str(uuid.uuid4())  # same id on every retry
    for _ in range(attempts):
        try:
            ticket = api.create(request_id, employee, role, system, reason.strip())
            return f"Ticket {ticket.id} is {ticket.status.value}"
        except TimeoutError:
            continue
        except HelpdeskError as error:
            return f"Error: {error}"  # retrying would not help
    return "Error: no reply from the ticket system. Check before trying again."


def build_server(api) -> FastMCP:
    server = FastMCP("helpdesk")

    @server.tool()
    def create_ticket(employee: str, system: str, reason: str) -> str:
        """Create an access request ticket that waits for human approval."""
        return submit(api, employee, system, reason)

    return server


if __name__ == "__main__":
    build_server(MockTicketAPI()).run()
