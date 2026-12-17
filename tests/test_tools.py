import pytest

from helpdesk.models import Status
from helpdesk.tools import Helpdesk, HelpdeskError


@pytest.fixture
def desk():
    return Helpdesk()


def make(desk):
    return desk.create_ticket("asha", "designer", "design-server", "new project")


def test_new_ticket_waits_for_approval(desk):
    assert make(desk).status == Status.PENDING_APPROVAL


def test_wrong_role_is_refused(desk):
    with pytest.raises(HelpdeskError, match="may not request"):
        desk.create_ticket("ravi", "designer", "finance-db", "curious")


def test_missing_policy(desk):
    with pytest.raises(HelpdeskError, match="No policy"):
        desk.check_policy("engineer", "moon-server")


def test_duplicate_ticket(desk):
    make(desk)
    with pytest.raises(HelpdeskError, match="Duplicate"):
        make(desk)


def test_approval(desk):
    ticket = desk.decide(make(desk).id, "meena", approve=True)
    assert (ticket.status, ticket.approver) == (Status.APPROVED, "meena")


def test_no_self_approval(desk):
    with pytest.raises(HelpdeskError, match="own request"):
        desk.decide(make(desk).id, "asha", approve=True)


def test_cannot_decide_twice(desk):
    ticket = make(desk)
    desk.decide(ticket.id, "meena", approve=False)
    with pytest.raises(HelpdeskError, match="already rejected"):
        desk.decide(ticket.id, "meena", approve=True)
