"""Optional server-bound identities. Missing variable means local role simulation."""

import json
import os
from secrets import compare_digest

from fastapi import HTTPException, Request

from app.core.auth import Role


def authenticate(request: Request):
    config = os.getenv("COPILOT_IDENTITIES")
    if config is None:
        return
    try:
        records = json.loads(config)
        if not isinstance(records, dict) or not records:
            raise ValueError
        identities = [(user, Role(item["role"]), item["token"]) for user, item in records.items()]
        secrets = [token for _, _, token in identities]
        if any(
            not isinstance(t, str) or not t.isascii() or len(t.strip()) < 32 for t in secrets
        ) or len(set(secrets)) != len(secrets):
            raise ValueError
    except (ValueError, TypeError, KeyError):
        raise HTTPException(503, "Invalid identity configuration") from None
    header = request.headers.get("authorization", "")
    for user, role, token in identities:
        if compare_digest(header.encode(), ("Bearer " + token).encode()):
            request.state.identity = (user, role.value)
            return
    raise HTTPException(401, "Bearer token required")


def principal(http: Request, user, role):
    return getattr(http.state, "identity", (user, role))
