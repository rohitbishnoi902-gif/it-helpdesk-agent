"""Run golden cases through the agent and count how many give the expected result."""
import json
from pathlib import Path

from langgraph.types import Command

from helpdesk.agent import build_agent
from helpdesk.mock_api import MockTicketAPI

CASES_FILE = Path(__file__).parent.parent / "eval" / "golden_cases.json"


def load_cases():
    return json.loads(CASES_FILE.read_text(encoding="utf-8"))


def run_case(case: dict) -> str:
    """Return what happened: 'paused' or the agent's final message."""
    api = MockTicketAPI()
    agent = build_agent(api)
    # Earlier requests that are still waiting (used for duplicate cases).
    for n, earlier in enumerate(case.get("setup", [])):
        agent.invoke(earlier_input(earlier), thread(f"{case['id']}-setup-{n}"))
    api.timeouts = case.get("api_timeouts", 0)
    config = thread(case["id"])
    result = agent.invoke(earlier_input(case), config)
    if "__interrupt__" in result:
        if "decision" not in case:
            return "paused"
        result = agent.invoke(Command(resume=case["decision"]), config)
    return result.get("message", "")


def earlier_input(item: dict) -> dict:
    return {"employee": item["employee"], "request": item["request"]}


def thread(name: str) -> dict:
    return {"configurable": {"thread_id": name}}


def passed(case: dict, outcome: str) -> bool:
    if case["expect"] == "paused":
        return outcome == "paused"
    return case["expect"] in outcome


def run_all(cases=None):
    """Return a list of (case, outcome, ok)."""
    results = []
    for case in cases or load_cases():
        outcome = run_case(case)
        results.append((case, outcome, passed(case, outcome)))
    return results
