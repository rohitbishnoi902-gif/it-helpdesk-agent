"""Print the task success rate. Exits with an error if any case fails."""
import sys
from collections import Counter

from helpdesk.evaluation import run_all

results = run_all()
total = len(results)
good = sum(ok for _, _, ok in results)
print(f"Task success rate: {good}/{total} = {good / total:.0%}")

by_group = Counter(), Counter()
for case, _, ok in results:
    by_group[0][case["group"]] += 1
    by_group[1][case["group"]] += ok
for group in by_group[0]:
    print(f"  {group:14} {by_group[1][group]}/{by_group[0][group]}")

for case, outcome, ok in results:
    if not ok:
        print(f"FAILED {case['id']}: expected '{case['expect']}', got '{outcome}'")
sys.exit(0 if good == total else 1)
