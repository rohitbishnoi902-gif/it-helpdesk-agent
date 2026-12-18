"""LangGraph flow: understand -> create ticket -> wait for approval -> decide."""
import asyncio
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt
from mcp.shared.memory import create_connected_server_and_client_session

from helpdesk.mcp_server import build_server
from helpdesk.tools import POLICIES, HelpdeskError

def keyword_pick(request: str) -> str | None:
    """Find a system by matching its known names in the sentence."""
    text = request.lower()
    for system in POLICIES:
        names = ALIASES.get(system, [system.replace("-", " ")])
        if any(name in text for name in names):
            return system
    return None


async def call_create_ticket(server, args: dict) -> str:
    """Call the ticket tool the way any MCP client would."""
    async with create_connected_server_and_client_session(server._mcp_server) as session:
        result = await session.call_tool("create_ticket", args)
        return result.content[0].text


# Other ways people name each system.
ALIASES = {
    "design-server": ["design server", "design-server"],
    "finance-db": ["finance db", "finance-db", "finance database"],
}


class State(TypedDict, total=False):
    employee: str
    request: str
    system: str
    ticket_id: int
    message: str
    policy: str


def build_agent(api, search_policy=None, pick_system=None):
    server = build_server(api)

    def understand(state: State):
        request = state["request"]
        if pick_system is None:
            system = keyword_pick(request)
        else:
            try:
                system = pick_system(request)
            except Exception:
                system = keyword_pick(request)  # the LLM failed, so use word matching
        if system:
            return {"system": system}
        return {"message": "I could not tell which system you need."}

    def create(state: State):
        args = {"employee": state["employee"], "system": state["system"],
                "reason": state["request"]}
        reply = asyncio.run(call_create_ticket(server, args))
        if not reply.startswith("Ticket "):
            return {"message": reply}
        return {"ticket_id": int(reply.split()[1])}

    def lookup(state: State):
        # Information for the approver only. It never decides anything.
        if search_policy is None:
            return {}
        found = search_policy(state["request"])
        if not found:
            return {"policy": "No matching policy found."}
        source, text = found[0]
        return {"policy": f"{source}: {text}"}

    def approval(state: State):
        # The graph pauses here. The human's answer becomes `answer`.
        answer = interrupt({
            "ticket_id": state["ticket_id"],
            "policy": state.get("policy", "Policy search is not switched on."),
        })
        try:
            ticket = api.desk.decide(
                state["ticket_id"], answer["approver"], answer["approve"])
        except HelpdeskError as error:
            return {"message": str(error)}
        return {"message": f"Ticket {ticket.id} {ticket.status.value}"}

    graph = StateGraph(State)
    graph.add_node("understand", understand)
    graph.add_node("create", create)
    graph.add_node("lookup", lookup)
    graph.add_node("approval", approval)
    graph.add_edge(START, "understand")
    graph.add_conditional_edges(
        "understand", lambda s: "create" if "system" in s else END, ["create", END])
    graph.add_conditional_edges(
        "create", lambda s: "lookup" if "ticket_id" in s else END, ["lookup", END])
    graph.add_edge("lookup", "approval")
    graph.add_edge("approval", END)
    return graph.compile(checkpointer=InMemorySaver())
