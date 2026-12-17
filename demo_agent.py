from langgraph.types import Command

from helpdesk.agent import build_agent
from helpdesk.mock_api import MockTicketAPI

agent = build_agent(MockTicketAPI())
config = {"configurable": {"thread_id": "request-1"}}

result = agent.invoke(
    {"employee": "asha", "request": "I need access to the design server"}, config)

if "__interrupt__" not in result:
    print(result["message"])
else:
    answer = input("Meena, approve this request? (y/n): ")
    result = agent.invoke(
        Command(resume={"approver": "meena", "approve": answer.lower() == "y"}), config)
    print(result["message"])
