"""Observe actual tool dispatches independently of the response's routing labels."""
from unittest.mock import Mock

from agents.tools import EnterpriseTools

# Several Python methods implement the same public routing operation.
ROUTES = {
    "query_no_receipt_percentage": "query_po_invoice_matching",
    "query_missing_oracle_invoice": "query_po_invoice_matching",
    "query_coupa_not_oracle": "query_supplier_xref",
    "query_invoice_reason": "query_invoice_exceptions",
}


def observe(tools: EnterpriseTools) -> Mock:
    return Mock(wraps=tools, spec=EnterpriseTools)


def routes(observer: Mock) -> list[str]:
    return [ROUTES.get(name, name) for name, _, _ in observer.method_calls]


def check_trace(case: dict, actual: list[str] | None, unchanged: bool | None) -> dict:
    contract = case["trace"]
    required = set(case["expected_tools"])
    allowed = set(contract["allowed"])
    forbidden = set(contract["forbidden"])
    limit = contract["max_calls"]
    if (not required <= allowed or allowed & forbidden
            or type(limit) is not int or limit < len(required)):
        raise ValueError(f"Inconsistent trace contract: {case['id']}")
    if actual is None or unchanged is None:
        return {"trace_verified": False}
    seen = set(actual)
    return {
        "trace_verified": True,
        "required_calls": required <= seen,
        "allowed_calls": seen <= allowed,
        "no_forbidden_calls": not seen & forbidden,
        "call_limit": len(actual) <= limit,
        "drafts_unchanged": unchanged,
    }
