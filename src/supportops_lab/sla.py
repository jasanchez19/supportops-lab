from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Dict, Optional

from .lifecycle import events_as_of
from .models import Policy, SlaResult, Ticket


def _iso(value: Optional[datetime]) -> Optional[str]:
    if value is None:
        return None
    return value.isoformat().replace("+00:00", "Z")


def _first_event(ticket: Ticket, kind: str, as_of: datetime) -> Optional[datetime]:
    return next((event.at for event in events_as_of(ticket, as_of) if event.kind == kind), None)


def _target_result(
    created_at: datetime,
    completed_at: Optional[datetime],
    as_of: datetime,
    target_hours: float,
) -> Dict[str, Any]:
    deadline = created_at + timedelta(hours=target_hours)
    endpoint = completed_at or as_of
    elapsed_hours = max(0.0, (endpoint - created_at).total_seconds() / 3600)
    utilization = elapsed_hours / target_hours

    if completed_at is not None:
        state = "met" if completed_at <= deadline else "breached"
    elif as_of > deadline:
        state = "breached"
    elif utilization >= 0.75:
        state = "at_risk"
    else:
        state = "within_target"

    return {
        "state": state,
        "target_hours": target_hours,
        "elapsed_hours": round(elapsed_hours, 2),
        "utilization_percent": round(utilization * 100, 1),
        "deadline": _iso(deadline),
        "completed_at": _iso(completed_at),
    }


def evaluate_sla(ticket: Ticket, priority: str, policy: Policy, as_of: datetime) -> SlaResult:
    if as_of.tzinfo is None:
        raise ValueError("as_of must include a timezone")
    if as_of < ticket.created_at:
        raise ValueError("as_of cannot predate ticket creation")
    targets = policy.sla_hours[priority]
    return SlaResult(
        ticket_id=ticket.id,
        response=_target_result(
            ticket.created_at,
            _first_event(ticket, "first_response", as_of),
            as_of,
            float(targets["response"]),
        ),
        resolution=_target_result(
            ticket.created_at,
            _first_event(ticket, "resolved", as_of),
            as_of,
            float(targets["resolution"]),
        ),
    )
