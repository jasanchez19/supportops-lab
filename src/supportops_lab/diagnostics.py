from __future__ import annotations

from typing import Any, Dict, List

from .models import DiagnosticResult, DiagnosticSession, Playbook


def run_diagnostic_session(session: DiagnosticSession, playbook: Playbook) -> DiagnosticResult:
    """Evaluate recorded observations against an ordered, bounded playbook."""
    checks: List[Dict[str, Any]] = []
    escalation_required = False
    next_action = None
    had_failure = False
    incomplete = False

    for check in playbook.checks:
        if check.evidence_key not in session.observations:
            incomplete = True
            next_action = check.instruction
            checks.append(
                {
                    "check_id": check.id,
                    "title": check.title,
                    "status": "not_recorded",
                    "instruction": check.instruction,
                    "evidence_key": check.evidence_key,
                    "observed": None,
                    "expected": check.expected,
                    "failure_action": check.on_fail,
                    "note": "Record this observation before continuing.",
                }
            )
            break

        observed = session.observations[check.evidence_key]
        passed = observed == check.expected
        checks.append(
            {
                "check_id": check.id,
                "title": check.title,
                "status": "passed" if passed else "failed",
                "instruction": check.instruction,
                "evidence_key": check.evidence_key,
                "observed": observed,
                "expected": check.expected,
                "failure_action": check.on_fail,
                "note": "Expected evidence recorded." if passed else check.failure_note,
            }
        )
        if passed:
            continue

        had_failure = True
        next_action = check.failure_note
        if check.on_fail == "escalate":
            escalation_required = True
            break
        if check.on_fail == "stop":
            break

    if incomplete:
        status = "incomplete"
    elif escalation_required:
        status = "escalated"
    elif had_failure:
        status = "needs_attention"
    else:
        status = "completed"

    return DiagnosticResult(
        session_id=session.id,
        ticket_id=session.ticket_id,
        playbook_id=session.playbook_id,
        status=status,
        escalation_required=escalation_required,
        checks=tuple(checks),
        next_action=next_action,
    )
