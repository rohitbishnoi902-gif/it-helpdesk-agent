"""Print the task success rate.

python run_eval.py                 word matching, golden cases
python run_eval.py --llm           LLM, golden cases
python run_eval.py --messy         word matching, messy requests
python run_eval.py --llm --messy   LLM, messy requests
"""
import sys
from collections import Counter

from helpdesk.evaluation import load_cases, run_all
from helpdesk.llm import picker_from_env

use_llm = "--llm" in sys.argv
file = "eval/messy_cases.json" if "--messy" in sys.argv else None

picker = None
if use_llm:
    picker = picker_from_env()
    if picker is None:
        raise SystemExit("No LLM key found. Fill in the .env file first.")

results = run_all(load_cases(file), pick_system=picker, pause=4.0 if use_llm else 0.0)
total = len(results)
good = sum(ok for _, _, ok in results)
print(f"{'LLM' if use_llm else 'Word matching'} on {file or 'golden cases'}: "
      f"task success rate {good}/{total} = {good / total:.0%}")

by_group = Counter(), Counter()
for case, _, ok in results:
    by_group[0][case["group"]] += 1
    by_group[1][case["group"]] += ok
for group in by_group[0]:
    print(f"  {group:14} {by_group[1][group]}/{by_group[0][group]}")

for case, outcome, ok in results:
    if not ok:
        print(f"FAILED {case['id']}: expected '{case['expect']}', got '{outcome}'")
sys.exit(0 if good == total or "--messy" in sys.argv or use_llm else 1)
