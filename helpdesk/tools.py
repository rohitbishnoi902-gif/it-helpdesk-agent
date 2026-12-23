"""Actions the agent will be allowed to take. All data is made up."""
from helpdesk.models import Status, Ticket
from helpdesk.users import USERS

# system -> roles that may request it
POLICIES = {
    "design-server": {"designer", "engineer"},
    "finance-db": {"accountant"},
}


class HelpdeskError(Exception):
    """A problem we can explain to the user."""


class Helpdesk:
    def __init__(self):
        self.tickets: dict[int, Ticket] = {}

    def check_policy(self, role: str, system: str) -> bool:
        if system not in POLICIES:
            raise HelpdeskError(f"No policy found for '{system}'")
        return role in POLICIES[system]

    def create_ticket(self, employee: str, role: str, system: str, reason: str) -> Ticket:
        if not self.check_policy(role, system):
            raise HelpdeskError(f"Role '{role}' may not request '{system}'")
        for t in self.tickets.values():
            if (t.employee, t.system, t.status) == (employee, system, Status.PENDING_APPROVAL):
                raise HelpdeskError(f"Duplicate: ticket {t.id} is already pending")
        ticket = Ticket(len(self.tickets) + 1, employee, system, reason)
        self.tickets[ticket.id] = ticket
        return ticket

    def check_can_decide(self, ticket_id: int, approver: str) -> Ticket:
        """Raise a clear error unless this person may decide this ticket now."""
        ticket = self.tickets.get(ticket_id)
        if ticket is None:
            raise HelpdeskError(f"Ticket {ticket_id} does not exist")
        if ticket.status != Status.PENDING_APPROVAL:
            raise HelpdeskError(f"Ticket {ticket_id} is already {ticket.status.value}")
        if approver == ticket.employee:
            raise HelpdeskError("You cannot approve your own request")
        if USERS.get(approver) != "manager":
            raise HelpdeskError("Only a manager can approve or reject requests")
        return ticket

    def decide(self, ticket_id: int, approver: str, approve: bool) -> Ticket:
        ticket = self.check_can_decide(ticket_id, approver)
        ticket.status = Status.APPROVED if approve else Status.REJECTED
        ticket.approver = approver
        return ticket
