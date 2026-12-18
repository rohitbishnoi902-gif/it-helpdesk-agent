from langgraph.types import Command

from helpdesk.agent import build_agent
from helpdesk.llm import picker_from_env
from helpdesk.mock_api import MockTicketAPI
from helpdesk.rag import build_index, search

index = build_index(80)
picker = picker_from_env()  # None if there is no key, so word matching is used
print("Using", "the LLM" if picker else "word matching")
agent = build_agent(MockTicketAPI(), lambda question: search(index, question, k=1),
                    pick_system=picker)
config = {"configurable": {"thread_id": "request-1"}}

request = input("What does Asha ask for? ") or "I need access to the design server"
result = agent.invoke({"employee": "asha", "request": request}, config)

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
