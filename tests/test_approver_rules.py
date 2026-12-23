import pytest

from helpdesk.service import HelpdeskService
from helpdesk.mock_api import MockTicketAPI
from helpdesk.models import Status
from helpdesk.tools import Helpdesk, HelpdeskError


def ticket_for_asha():
    desk = Helpdesk()
    return desk, desk.create_ticket("asha", "designer", "design-server", "project")


def test_engineer_cannot_approve():
    desk, ticket = ticket_for_asha()
    with pytest.raises(HelpdeskError, match="Only a manager"):
        desk.decide(ticket.id, "ravi", True)
    assert ticket.status == Status.PENDING_APPROVAL


def test_unknown_person_cannot_approve():
    desk, ticket = ticket_for_asha()
    with pytest.raises(HelpdeskError, match="Only a manager"):
        desk.decide(ticket.id, "bob", True)


def test_manager_can_approve():
    desk, ticket = ticket_for_asha()
    assert desk.decide(ticket.id, "meena", True).status == Status.APPROVED


def fake_search(question):
    return [("design_server.md", "# Design server access Only designers may ask.")]


def start(service, employee="asha", text="I need the design server"):
    return service.submit(employee, text)


def test_service_full_flow():
    service = HelpdeskService(MockTicketAPI(), fake_search)
    result = start(service)
    assert result["status"] == "waiting"
    assert "Only designers" in result["policy"]
    (thread_id,) = service.pending
    outcome = service.decide(thread_id, "meena", True)
    assert outcome == {"ok": True, "message": "Ticket 1 approved"}
    assert not service.pending
    assert any("approved ticket #1" in line for line in service.steps)


def test_wrong_person_does_not_end_the_request():
    service = HelpdeskService(MockTicketAPI(), fake_search)
    start(service)
    (thread_id,) = service.pending
    assert service.decide(thread_id, "ravi", True)["ok"] is False
    assert thread_id in service.pending  # still waiting
    assert service.decide(thread_id, "meena", False)["message"] == "Ticket 1 rejected"


def test_refused_request_never_waits():
    service = HelpdeskService(MockTicketAPI(), fake_search)
    result = start(service, "asha", "I need the finance database")
    assert result["status"] == "done" and "may not request" in result["message"]
    assert not service.pending


def test_service_works_when_policy_search_is_off():
    service = HelpdeskService(MockTicketAPI())  # no policy search at all
    result = start(service)
    assert result["status"] == "waiting"
    assert any("Policy search is off" in line for line in service.steps)
    (thread_id,) = service.pending
    assert service.decide(thread_id, "meena", True)["ok"] is True
