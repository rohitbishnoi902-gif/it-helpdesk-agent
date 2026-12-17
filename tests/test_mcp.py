from helpdesk.mcp_server import submit
from helpdesk.mock_api import MockTicketAPI


def ask(api, employee="asha", reason="new project"):
    return submit(api, employee, "design-server", reason)


def test_retry_does_not_duplicate():
    api = MockTicketAPI(timeouts=1)
    assert ask(api) == "Ticket 1 is pending_approval"
    assert len(api.desk.tickets) == 1


def test_gives_clear_error_after_three_timeouts():
    api = MockTicketAPI(timeouts=3)
    assert "no reply" in ask(api)
    assert len(api.desk.tickets) == 1


def test_validation():
    api = MockTicketAPI()
    assert "unknown employee" in ask(api, employee="bob")
    assert "reason" in ask(api, reason="  ")
    assert not api.desk.tickets
