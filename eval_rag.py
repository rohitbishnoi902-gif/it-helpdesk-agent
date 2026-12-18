"""Measure recall: how often do the top 2 pieces contain the answer?"""
from helpdesk.rag import build_index, search

CASES = [
    ("Who can ask for the design server?", "designers and engineers"),
    ("When is my design access taken away?", "90 days"),
    ("Who approves finance database requests?", "finance head"),
    ("Can I download salaries into Excel?", "spreadsheet is not allowed"),
    ("How long can I change finance records?", "30 days"),
    ("Can I use the VPN on my own computer?", "issued by the company"),
    ("When does a VPN session end?", "8 hours"),
    ("My laptop was stolen, what now?", "within one hour"),
    ("How long must a password be?", "14 characters"),
    ("I typed the wrong password many times", "locked for 15 minutes"),
    ("When do I get a new laptop?", "every four years"),
    ("What do I do with my laptop when I resign?", "last working day"),
]

for size in (20, 80):
    index = build_index(size)
    missed = [q for q, answer in CASES
              if not any(answer in text for _, text in search(index, q))]
    hits = len(CASES) - len(missed)
    print(f"chunk size {size}: recall@2 = {hits}/{len(CASES)}")
    for q in missed:
        print("   missed:", q)
