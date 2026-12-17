"""A pretend company ticket API. It can be told to time out."""
from helpdesk.tools import Helpdesk


class MockTicketAPI:
    def __init__(self, timeouts: int = 0):
        self.desk = Helpdesk()
        self.timeouts = timeouts  # how many calls will time out
        self.seen: dict[str, int] = {}  # request_id -> ticket id

    def create(self, request_id, employee, role, system, reason):
        if request_id not in self.seen:
            ticket = self.desk.create_ticket(employee, role, system, reason)
            self.seen[request_id] = ticket.id
        if self.timeouts > 0:
            # Worst case: the ticket was saved but the reply got lost.
            self.timeouts -= 1
            raise TimeoutError
        return self.desk.tickets[self.seen[request_id]]
