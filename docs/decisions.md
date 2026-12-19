# Decision notes

## Why RAG for policies?
Policies change, and an approver needs to see the exact wording that applies to a request. Searching the policy text lets the agent show it with a source file name. With only five short documents, plain keyword search or just putting everything in front of the approver would also work. I chose Chroma to practise a setup that can grow to many longer documents. The policy text is information for the human only. It never decides who gets access.

## Why a fixed approval step?
Granting access is a decision with real consequences, and an LLM can be tricked by the text it reads. The graph always pauses for a human, and the checkpointer saves its state, so the decision can come minutes or days later. Self-approval is blocked in code. The MCP server offers no approve tool, so an AI client cannot approve anything.

## Why are the rules in Python and not in a prompt?
A prompt is a request and can be argued with. Code is a rule. The LLM is used only for understanding messy wording, and its answer is accepted only if it exactly matches a known system name.

## Why an MCP server?
It puts ticket creation behind a standard interface with validation, retries and clear errors, so any MCP-capable AI app could use the same tool. Each retry reuses one request ID, so a lost reply cannot create a second ticket.

## What I would improve
- **Check the approver's authority.** The code blocks self-approval but does not check that the approver is a manager.
- **Use a real database.** Tickets live in memory, and the agent and MCP server run in one process so they can share them. A separate server needs shared storage.
- **A bigger evaluation.** More messy requests written by other people, and longer policies, so the retrieval numbers mean more.
- **Evaluate the LLM in CI** with a secret key, or with a small local model.
- **Test with real PDF policies**, which are messier than the markdown files I wrote.
- **Login for users.** Roles come from a made-up staff list, and the approver's identity is typed in. A real app would take both from a login.
