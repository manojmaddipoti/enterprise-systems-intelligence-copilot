"""Single-read CLI. External providers see only the validated synthetic ID."""

import argparse
import json
import os
import re
from time import perf_counter

import httpx

from agents.orchestrator import Orchestrator
from app.schemas.chat import ChatRequest

NAME = "investigate_invoice"
SCHEMA = {
    "type": "object",
    "properties": {"invoice": {"type": "string"}},
    "required": ["invoice"],
    "additionalProperties": False,
}


def proposal(provider, model, invoice):
    prompt = f"Use {NAME} to inspect the matching policy for {invoice}."
    if provider == "claude":
        url = "https://api.anthropic.com/v1/messages"
        headers = {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"}
        payload = {
            "model": model,
            "max_tokens": 512,
            "messages": [{"role": "user", "content": prompt}],
            "tools": [
                {"name": NAME, "description": "Read a synthetic AP hold", "input_schema": SCHEMA}
            ],
        }
    elif provider == "openai":
        url = "https://api.openai.com/v1/responses"
        headers = {"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"]}
        payload = {
            "model": model,
            "max_output_tokens": 512,
            "input": prompt,
            "store": False,
            "tools": [{"type": "function", "name": NAME, "strict": True, "parameters": SCHEMA}],
        }
    else:
        raise ValueError("Unsupported provider")
    response = httpx.post(url, headers=headers, json=payload, timeout=15)
    response.raise_for_status()
    data = response.json()
    if provider == "claude":
        calls = [c for c in data["content"] if c["type"] == "tool_use"]
        args = calls[0]["input"] if calls else None
    else:
        calls = [c for c in data["output"] if c["type"] == "function_call"]
        args = json.loads(calls[0]["arguments"]) if calls else None
    if len(calls) != 1 or calls[0]["name"] != NAME or args != {"invoice": invoice}:
        raise ValueError("Refused missing, extra or out-of-scope tool call")
    return {k: data["usage"][k] for k in ("input_tokens", "output_tokens")}


def investigate(invoice, provider="local", model=None, rates=None):
    if not re.fullmatch(r"INV-[0-9]{1,12}", invoice):
        raise ValueError("Expected one INV-number")
    started = perf_counter()
    usage = {"input_tokens": 0, "output_tokens": 0}
    cost = 0
    if provider != "local":
        if not model:
            raise ValueError("Set --model explicitly")
        usage = proposal(provider, model, invoice)
        cost = sum(t * r for t, r in zip(usage.values(), rates)) / 1e6 if rates else None
    result = Orchestrator().handle(
        ChatRequest(message=f"Check {invoice} against three-way matching policy")
    )
    return dict(
        result.model_dump(),
        provider=provider,
        model=model,
        usage=usage,
        estimated_api_usd=cost,
        elapsed_ms=round((perf_counter() - started) * 1000, 2),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("invoice")
    parser.add_argument("--provider", choices=["local", "claude", "openai"], default="local")
    parser.add_argument("--model")
    parser.add_argument(
        "--rates", type=float, nargs=2, help="USD per million input and output tokens"
    )
    print(json.dumps(investigate(**vars(parser.parse_args())), indent=2))
