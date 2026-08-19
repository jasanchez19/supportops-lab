from __future__ import annotations

from collections import Counter
from datetime import datetime
from typing import Any, Dict, List, Optional

from .diagnostics import run_diagnostic_session
from .models import Workspace
from .sla import evaluate_sla
from .triage import triage_ticket


def _iso(value: datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")


def _mean(values: List[float]) -> Optional[float]:
    return round(sum(values) / len(values), 2) if values else None


def analyze_workspace(workspace: Workspace, as_of: Optional[datetime] = None) -> Dict[str, Any]:
    """Analyze tickets, diagnostic evidence, SLA state, and operating metrics."""
    as_of = as_of or workspace.policy.reporting_as_of
    if as_of.tzinfo is None:
        raise ValueError("as_of must include a timezone")

    triage_results = [triage_ticket(ticket, workspace.policy, workspace.articles) for ticket in workspace.tickets]
    triage_by_ticket = {result.ticket_id: result for result in triage_results}
    sla_results = [
        evaluate_sla(ticket, triage_by_ticket[ticket.id].priority, workspace.policy, as_of)
        for ticket in workspace.tickets
    ]
    playbooks = workspace.playbook_index()
    diagnostic_results = [
        run_diagnostic_session(session, playbooks[session.playbook_id])
        for session in workspace.diagnostic_sessions
    ]

    resolution_hours = []
    ticket_rows = []
    for ticket in workspace.tickets:
        triage = triage_by_ticket[ticket.id]
        sla = next(item for item in sla_results if item.ticket_id == ticket.id)
        resolved = next((event.at for event in ticket.events if event.kind == "resolved"), None)
        if resolved:
            resolution_hours.append((resolved - ticket.created_at).total_seconds() / 3600)
        ticket_rows.append(
            {
                "id": ticket.id,
                "title": ticket.title,
                "status": ticket.status,
                "category": ticket.category,
                "requester_id": ticket.requester_id,
                "channel": ticket.channel,
                "created_at": _iso(ticket.created_at),
                "impact": ticket.impact,
                "urgency": ticket.urgency,
                "security_flags": list(ticket.security_flags),
                "symptoms": list(ticket.symptoms),
                "priority": triage.priority,
                "queue": triage.queue,
                "triage_reasons": list(triage.reasons),
                "knowledge_matches": list(triage.matched_articles),
                "matches_expected_triage": triage.matches_expected,
                "sla": {"response": dict(sla.response), "resolution": dict(sla.resolution)},
                "timeline": [
                    {
                        "at": _iso(event.at),
                        "kind": event.kind,
                        "actor": event.actor,
                        "note": event.note,
                    }
                    for event in ticket.events
                ],
            }
        )

    priority_counts = Counter(result.priority for result in triage_results)
    queue_counts = Counter(result.queue for result in triage_results)
    status_counts = Counter(ticket.status for ticket in workspace.tickets)
    response_breaches = sum(result.response["state"] == "breached" for result in sla_results)
    resolution_breaches = sum(result.resolution["state"] == "breached" for result in sla_results)
    at_risk = sum(
        result.response["state"] == "at_risk" or result.resolution["state"] == "at_risk"
        for result in sla_results
    )

    return {
        "metadata": {
            "schema_version": "1.0",
            "generated_as_of": _iso(as_of),
            "data_classification": "synthetic",
            "sla_clock": "elapsed clock hours",
        },
        "summary": {
            "ticket_count": len(workspace.tickets),
            "open_ticket_count": sum(ticket.status != "resolved" for ticket in workspace.tickets),
            "resolved_ticket_count": status_counts.get("resolved", 0),
            "triage_accuracy_percent": round(
                100 * sum(result.matches_expected for result in triage_results) / len(triage_results), 1
            ),
            "response_sla_breaches": response_breaches,
            "resolution_sla_breaches": resolution_breaches,
            "tickets_at_risk": at_risk,
            "mean_resolution_hours": _mean(resolution_hours),
            "diagnostic_escalations": sum(result.escalation_required for result in diagnostic_results),
            "priority_distribution": dict(sorted(priority_counts.items())),
            "queue_distribution": dict(sorted(queue_counts.items())),
            "status_distribution": dict(sorted(status_counts.items())),
        },
        "tickets": ticket_rows,
        "diagnostics": [
            {
                "session_id": result.session_id,
                "ticket_id": result.ticket_id,
                "playbook_id": result.playbook_id,
                "status": result.status,
                "escalation_required": result.escalation_required,
                "next_action": result.next_action,
                "checks": list(result.checks),
            }
            for result in diagnostic_results
        ],
    }

