from fastapi import APIRouter, Request

from app.core.auth import can_view_audit
from app.core.exceptions import forbidden
from app.core.identity import principal
from db.duckdb.repository import Repository

router = APIRouter()


@router.get("/audit/events")
def audit_events(http: Request, role: str = "APP_ADMIN") -> list[dict]:
    _, role = principal(http, '', role)
    if not can_view_audit(role):
        raise forbidden("Only APP_ADMIN and APP_AUDITOR can view audit events.")
    return Repository().list_audit_events()
