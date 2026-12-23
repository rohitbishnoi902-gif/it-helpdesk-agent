"""Streamlit screen for the IT Helpdesk Agent. Run: streamlit run app.py"""
import streamlit as st

from helpdesk.llm import picker_from_env
from helpdesk.mock_api import MockTicketAPI
from helpdesk.rag import build_index
from helpdesk.rag import search as search_index
from helpdesk.service import HelpdeskService, clean_policy
from helpdesk.users import USERS

st.set_page_config(page_title="IT Helpdesk Agent", page_icon="🎫", layout="wide")


@st.cache_resource
def get_service() -> HelpdeskService:
    """One shared helpdesk for every browser tab, so two people can try it together."""
    picker = picker_from_env()
    search = None
    try:
        index = build_index(80)
        search = lambda question: search_index(index, question, k=1)
    except Exception:
        pass  # the app still works without policy search
    service = HelpdeskService(MockTicketAPI(), search, picker)
    service.understanding = "LLM" if picker else "word matching"
    return service


def show_policy(policy: str):
    source, text = clean_policy(policy)
    with st.expander(f"Policy the approver will see ({source})"):
        st.write(text)


service = get_service()

st.title("IT Helpdesk Agent")
st.caption("The agent proposes. A human approves. All data in this app is made up.")

user = st.sidebar.selectbox("Signed in as", list(USERS))
role = USERS[user]
st.sidebar.write(f"Role: **{role}**")
st.sidebar.write(f"Understanding requests: **{service.understanding}**")
st.sidebar.write(f"Policy search: **{'on' if service.policy_search_on else 'off'}**")
st.sidebar.button("Refresh")

flash = st.session_state.pop("flash", None)
if flash:
    st.success(flash)

request_tab, approvals_tab, tickets_tab, steps_tab = st.tabs(
    ["Request access", "Approvals", "All tickets", "Agent steps"])

with request_tab:
    text = st.text_area("What do you need?",
                        placeholder="For example: I need the server for designing")
    if st.button("Send request", type="primary", disabled=not text.strip()):
        with st.spinner("The agent is working..."):
            result = service.submit(user, text.strip())
        if result["status"] == "waiting":
            st.success(f"Ticket #{result['ticket_id']} created. "
                       "It is waiting for a manager's approval.")
            show_policy(result["policy"])
        else:
            st.warning(result["message"])

with approvals_tab:
    if role != "manager":
        st.info("Only managers can approve or reject requests. Sign in as meena to try it.")
    elif not service.pending:
        st.write("Nothing is waiting for approval.")
    else:
        for thread_id, item in list(service.pending.items()):
            with st.container(border=True):
                st.markdown(f"**Ticket #{item['ticket_id']}** from **{item['employee']}**")
                st.write(f"Request: {item['request']}")
                show_policy(item["policy"])
                approve_col, reject_col, _ = st.columns([1, 1, 6])
                for column, label, value in ((approve_col, "Approve", True),
                                             (reject_col, "Reject", False)):
                    if column.button(label, key=f"{label}-{thread_id}"):
                        outcome = service.decide(thread_id, user, value)
                        st.session_state["flash"] = outcome["message"]
                        st.rerun()

with tickets_tab:
    rows = [{"id": t.id, "employee": t.employee, "system": t.system,
             "status": t.status.value, "approver": t.approver or ""}
            for t in service.api.desk.tickets.values()]
    if rows:
        st.dataframe(rows, hide_index=True)
    else:
        st.write("No tickets yet.")

with steps_tab:
    st.caption("What the agent did, newest first")
    for line in reversed(service.steps[-60:]):
        st.text(line)
