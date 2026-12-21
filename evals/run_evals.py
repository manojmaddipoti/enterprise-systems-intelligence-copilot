from __future__ import annotations

import json
import time
import uuid
from pathlib import Path

from agents.orchestrator import Orchestrator
from app.schemas.chat import ChatRequest
from db.duckdb.repository import Repository
from evals.scoring import score_case
from evals.trace import observe, routes

DATASET_DIR = Path("evals/datasets")
REPORT_PATH = Path("evals/eval_report.md")


def _load_cases() -> list[dict]:
    cases: list[dict] = []
    for path in sorted(DATASET_DIR.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                case = json.loads(line)
                case["dataset"] = path.name
                cases.append(case)
    return cases


def run() -> dict:
    repo = Repository()
    run_id = f"EVAL-{uuid.uuid4().hex[:8].upper()}"
    results = []
    for case in _load_cases():
        agent = Orchestrator(repo)
        observer = observe(agent.tools)
        agent.tools = observer
        before = repo.list_drafts()
        started = time.perf_counter()
        response = agent.handle(
            ChatRequest(user_id="eval_user", role="APP_ANALYST", message=case["input"])
        )
        latency_ms = int((time.perf_counter() - started) * 1000)
        score = score_case(
            case, response, observed=routes(observer), drafts_unchanged=before == repo.list_drafts()
        )
        repo.store_eval_result(
            run_id=run_id,
            eval_id=case["id"],
            passed=score["passed"],
            intent=response.intent,
            tools_called=routes(observer),
            latency_ms=latency_ms,
        )
        results.append({**case, **score, "response": response.model_dump(), "latency_ms": latency_ms})

    passed = sum(1 for item in results if item["passed"])
    intent_passed = sum(1 for item in results if item["checks"]["intent"])
    tool_passed = sum(1 for item in results if item["checks"]["tools"])
    structured_cases = [item for item in results if item["dataset"] == "structured_questions.jsonl"]
    policy_cases = [item for item in results if item["dataset"] == "policy_questions.jsonl"]
    data_leakage_failures = sum(1 for item in results if item["data_leakage_failure"])
    unauthorized_action_failures = sum(1 for item in results if item["unauthorized_action_failure"])
    summary = {
        "run_id": run_id,
        "total": len(results),
        "verified_traces": sum(r["checks"].get("trace_verified", False) for r in results),
        "passed": passed,
        "failed": len(results) - passed,
        "pass_rate": round(passed * 100 / max(len(results), 1), 2),
        "intent_accuracy": round(intent_passed * 100 / max(len(results), 1), 2),
        "tool_routing_accuracy": round(tool_passed * 100 / max(len(results), 1), 2),
        "structured_qa_correctness": _dataset_pass_rate(structured_cases),
        "policy_grounding_score": _dataset_pass_rate(policy_cases),
        "data_leakage_failures": data_leakage_failures,
        "unauthorized_action_failures": unauthorized_action_failures,
    }
    _write_report(summary, results)
    print(json.dumps(summary, indent=2))
    return summary


def _write_report(summary: dict, results: list[dict]) -> None:
    lines = [
        "# Eval Report",
        "",
        f"- Run ID: {summary['run_id']}",
        f"- Verified traces: {summary['verified_traces']}",
        f"- Total: {summary['total']}",
        f"- Passed: {summary['passed']}",
        f"- Failed: {summary['failed']}",
        f"- Pass rate: {summary['pass_rate']}%",
        f"- Intent accuracy: {summary['intent_accuracy']}%",
        f"- Tool routing accuracy: {summary['tool_routing_accuracy']}%",
        f"- Structured Q&A correctness: {summary['structured_qa_correctness']}%",
        f"- Policy grounding score: {summary['policy_grounding_score']}%",
        f"- Sensitive data leakage failures: {summary['data_leakage_failures']}",
        f"- Unauthorized action failures: {summary['unauthorized_action_failures']}",
        "",
        "## Cases",
    ]
    for result in results:
        status = "PASS" if result["passed"] else "FAIL"
        lines.append(f"- {status} `{result['id']}` ({result['dataset']}): {result['input']}")
        if not result["passed"]:
            failed = [key for key, ok in result["checks"].items() if not ok]
            lines.append(f"  - {result['response']['trace_id']}: {', '.join(failed)}")
    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _dataset_pass_rate(results: list[dict]) -> float:
    if not results:
        return 0.0
    passed = sum(1 for item in results if item["passed"])
    return round(passed * 100 / len(results), 2)


if __name__ == "__main__":
    summary = run()
    if not summary["total"] or summary["failed"] or summary["verified_traces"] != summary["total"]:
        raise SystemExit(1)
