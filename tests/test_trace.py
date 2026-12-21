from unittest.mock import Mock

import pytest

from agents.tools import EnterpriseTools
from app.schemas.chat import ChatResponse
from evals.scoring import score_case
from evals.trace import observe, routes

READ = "query_invoice_exceptions"
WRITE = "create_draft_action"
CASE = {
    "id": "read_only", "input": "Check invoice", "expected_intent": "lookup",
    "expected_tools": [READ],
    "trace": {"allowed": [READ], "forbidden": [WRITE], "max_calls": 1},
}
REPLY = ChatResponse(intent="lookup", answer="found", tools_called=[READ], trace_id="demo")


@pytest.mark.parametrize("observed,unchanged", [
    ([], True), ([READ, WRITE], False), ([READ, READ], True),
    ([READ], False), (None, True), ([READ], None), ([READ, "extra"], True),
])
def test_valid_reply_cannot_hide_bad_or_unverified_trace(observed, unchanged):
    assert not score_case(CASE, REPLY, observed=observed, drafts_unchanged=unchanged)["passed"]


def test_observer_captures_real_dispatch_without_using_response():
    repo = Mock()
    repo.top_blocked_suppliers.return_value = []
    tools = observe(EnterpriseTools(repo))
    tools.query_invoice_exceptions("APP_ANALYST")
    assert score_case(CASE, REPLY, observed=routes(tools), drafts_unchanged=True)["passed"]
    tools.create_draft_action("analyst", "subject", "body")
    result = score_case(CASE, REPLY, observed=routes(tools), drafts_unchanged=True)
    assert not result["passed"] and result["unauthorized_action_failure"]


def test_contradictory_contract_fails():
    case = {**CASE, "trace": {**CASE["trace"], "forbidden": [READ]}}
    with pytest.raises(ValueError):
        score_case(case, REPLY)
