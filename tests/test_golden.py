import pytest

from helpdesk.evaluation import load_cases, passed, run_case


def test_enough_cases():
    assert len(load_cases()) >= 30


@pytest.mark.parametrize("case", load_cases(), ids=lambda c: c["id"])
def test_golden_case(case):
    outcome = run_case(case)
    assert passed(case, outcome), f"expected '{case['expect']}', got '{outcome}'"
