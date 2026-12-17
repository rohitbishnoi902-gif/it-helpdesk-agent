from langgraph.types import Command

from helpdesk.agent import build_agent
from helpdesk.models import Status
from helpdesk.tools import Helpdesk


def start(request, employee="asha"):
    desk = Helpdesk()
    agent = build_agent(desk)
    config = {"configurable": {"thread_id": "1"}}
    result = agent.invoke({"employee": employee, "request": request}, config)
    return desk, agent, config, result


def test_pauses_for_approval():
    desk, _, _, result = start("I need access to the design server")
    assert "__interrupt__" in result
    assert desk.tickets[1].status == Status.PENDING_APPROVAL


def test_resumes_after_approval():
    desk, agent, config, _ = start("I need access to the design server")
    result = agent.invoke(Command(resume={"approver": "meena", "approve": True}), config)
    assert result["message"] == "Ticket 1 approved"
    assert len(desk.tickets) == 1


def test_unclear_request_makes_no_ticket():
    desk, _, _, result = start("my laptop is slow")
    assert not desk.tickets
    assert "could not tell" in result["message"]
