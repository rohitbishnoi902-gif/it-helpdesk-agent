from langgraph.types import Command

from helpdesk.agent import build_agent
from helpdesk.mock_api import MockTicketAPI
from helpdesk.rag import build_index, search

index = build_index(80)
agent = build_agent(MockTicketAPI(), lambda question: search(index, question, k=1))
config = {"configurable": {"thread_id": "request-1"}}

result = agent.invoke(
    {"employee": "asha", "request": "I need access to the design server"}, config)

if "__interrupt__" not in result:
    print(result["message"])
else:
    info = result["__interrupt__"][0].value
    print("Ticket", info["ticket_id"], "is waiting for approval.")
    print("Policy found:", info["policy"])
    answer = input("Meena, approve this request? (y/n): ")
    result = agent.invoke(
        Command(resume={"approver": "meena", "approve": answer.lower() == "y"}), config)
    print(result["message"])
