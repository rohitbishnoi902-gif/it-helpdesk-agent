"""LangGraph flow: understand -> create ticket -> wait for approval -> decide."""
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from helpdesk.tools import POLICIES, Helpdesk, HelpdeskError

# Made-up staff directory. The role comes from here, never from the chat.
USERS = {"asha": "designer", "ravi": "engineer", "meena": "manager"}


class State(TypedDict, total=False):
    employee: str
    request: str
    system: str
    ticket_id: int
    message: str


def build_agent(desk: Helpdesk):
    def understand(state: State):
        text = state["request"].lower().replace("-", " ")
        for system in POLICIES:
            if system.replace("-", " ") in text:
                return {"system": system}
        return {"message": "I could not tell which system you need."}

    def create(state: State):
        role = USERS.get(state["employee"])
        if role is None:
            return {"message": "Unknown employee."}
        try:
            ticket = desk.create_ticket(
                state["employee"], role, state["system"], state["request"])
        except HelpdeskError as error:
            return {"message": str(error)}
        return {"ticket_id": ticket.id}

    def approval(state: State):
        # The graph pauses here. The human's answer becomes `answer`.
        answer = interrupt({"ticket_id": state["ticket_id"]})
        try:
            ticket = desk.decide(
                state["ticket_id"], answer["approver"], answer["approve"])
        except HelpdeskError as error:
            return {"message": str(error)}
        return {"message": f"Ticket {ticket.id} {ticket.status.value}"}

    graph = StateGraph(State)
    graph.add_node("understand", understand)
    graph.add_node("create", create)
    graph.add_node("approval", approval)
    graph.add_edge(START, "understand")
    graph.add_conditional_edges(
        "understand", lambda s: "create" if "system" in s else END, ["create", END])
    graph.add_conditional_edges(
        "create", lambda s: "approval" if "ticket_id" in s else END, ["approval", END])
    graph.add_edge("approval", END)
    return graph.compile(checkpointer=InMemorySaver())
