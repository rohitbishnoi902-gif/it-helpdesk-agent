"""Glue between the screen and the agent. No Streamlit code in here."""
import uuid
from datetime import datetime

from langgraph.types import Command

from helpdesk.agent import build_agent
from helpdesk.tools import HelpdeskError


def clean_policy(policy: str) -> tuple[str, str]:
    """Split 'file.md: # Title text...' into (file name, readable text)."""
    source, _, text = policy.partition(": ")
    return source, text.lstrip("# ").strip()


class HelpdeskService:
    def __init__(self, api, search_policy=None, pick_system=None):
        self.api = api
        self.agent = build_agent(api, search_policy, pick_system)
        self.pending = {}  # thread_id -> details of a request waiting for a manager
        self.steps = []    # plain-English log of what the agent did
        self.understanding = "word matching"
        self.policy_search_on = search_policy is not None

    def log(self, text: str):
        self.steps.append(f"{datetime.now():%H:%M:%S}  {text}")

    def describe(self, node: str, data: dict) -> str:
        if node == "understand":
            return f"Picked system: {data['system']}" if "system" in data else data["message"]
        if node == "create":
            return f"Created ticket #{data['ticket_id']}" if "ticket_id" in data else data["message"]
        if node == "lookup":
            if "policy" not in data:
                return "Policy search is off, so no policy was looked up"
            return f"Found policy: {clean_policy(data['policy'])[0]}"
        return data.get("message", node)

    def _run(self, payload, thread_id: str, employee: str, request: str) -> dict:
        config = {"configurable": {"thread_id": thread_id}}
        outcome = {"status": "done", "message": ""}
        for update in self.agent.stream(payload, config, stream_mode="updates"):
            for node, data in update.items():
                data = data or {}  # a step that returns nothing gives None
                if node == "__interrupt__":
                    info = data[0].value
                    self.pending[thread_id] = {
                        "ticket_id": info["ticket_id"], "employee": employee,
                        "request": request, "policy": info["policy"]}
                    self.log(f"Paused: ticket #{info['ticket_id']} waits for a manager")
                    outcome = {"status": "waiting", "ticket_id": info["ticket_id"],
                               "policy": info["policy"], "message": ""}
                else:
                    self.log(self.describe(node, data))
                    if "message" in data:
                        outcome["message"] = data["message"]
        return outcome

    def submit(self, employee: str, request: str) -> dict:
        thread_id = f"req-{uuid.uuid4().hex[:8]}"
        self.log(f"{employee} asked: {request[:70]}")
        return self._run({"employee": employee, "request": request},
                         thread_id, employee, request)

    def decide(self, thread_id: str, approver: str, approve: bool) -> dict:
        item = self.pending.get(thread_id)
        if item is None:
            return {"ok": False, "message": "That request is no longer waiting."}
        try:  # check first, so a wrong click never ends the paused request
            self.api.desk.check_can_decide(item["ticket_id"], approver)
        except HelpdeskError as error:
            self.log(f"Refused: {error}")
            return {"ok": False, "message": str(error)}
        del self.pending[thread_id]
        self.log(f"{approver} {'approved' if approve else 'rejected'} ticket #{item['ticket_id']}")
        result = self._run(Command(resume={"approver": approver, "approve": approve}),
                           thread_id, item["employee"], item["request"])
        return {"ok": True, "message": result["message"]}
