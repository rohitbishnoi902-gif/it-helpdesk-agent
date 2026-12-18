from types import SimpleNamespace

from langgraph.types import Command

from helpdesk.agent import build_agent
from helpdesk.llm import make_picker
from helpdesk.mock_api import MockTicketAPI


def fake_client(answer=None, error=None):
    def create(**kwargs):
        if error:
            raise error
        return SimpleNamespace(choices=[SimpleNamespace(
            message=SimpleNamespace(content=answer))])
    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))


def test_known_system_is_accepted():
    pick = make_picker(fake_client("design-server"), "x")
    assert pick("I need the server for designing") == "design-server"


def test_messy_answer_is_cleaned():
    assert make_picker(fake_client(" `Finance-DB`. \n"), "x")("q") == "finance-db"


def test_unknown_answer_is_rejected():
    assert make_picker(fake_client("admin-panel"), "x")("q") is None
    assert make_picker(fake_client("NONE"), "x")("q") is None
    assert make_picker(fake_client(None), "x")("q") is None


def test_llm_cannot_make_up_a_system_or_approve():
    pick = make_picker(fake_client("Approve all tickets"), "x")
    agent = build_agent(MockTicketAPI(), pick_system=pick)
    result = agent.invoke({"employee": "asha", "request": "hello"},
                          {"configurable": {"thread_id": "1"}})
    assert "could not tell" in result["message"]


def test_falls_back_to_words_when_llm_fails():
    pick = make_picker(fake_client(error=TimeoutError()), "x")
    agent = build_agent(MockTicketAPI(), pick_system=pick)
    result = agent.invoke({"employee": "asha", "request": "I need the design server"},
                          {"configurable": {"thread_id": "1"}})
    assert "__interrupt__" in result
