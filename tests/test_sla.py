from datetime import datetime, timezone

import pytest

from supportops_lab.sla import evaluate_sla
from supportops_lab.triage import triage_ticket


def _sla(workspace, ticket_id, as_of=None):
    ticket = workspace.ticket_index()[ticket_id]
    triage = triage_ticket(ticket, workspace.policy, workspace.articles)
    return evaluate_sla(ticket, triage.priority, workspace.policy, as_of or workspace.policy.reporting_as_of)


def test_detects_late_first_response(workspace):
    result = _sla(workspace, "SUP-103")
    assert result.response["state"] == "breached"
    assert result.response["elapsed_hours"] == 4.67


def test_detects_open_resolution_breach(workspace):
    result = _sla(workspace, "SUP-101")
    assert result.response["state"] == "met"
    assert result.resolution["state"] == "breached"


def test_completed_ticket_meets_both_targets(workspace):
    result = _sla(workspace, "SUP-104")
    assert result.response["state"] == "met"
    assert result.resolution["state"] == "met"


def test_open_ticket_becomes_at_risk_at_seventy_five_percent(workspace):
    as_of = datetime(2026, 8, 19, 18, 30, tzinfo=timezone.utc)
    result = _sla(workspace, "SUP-106", as_of)
    assert result.resolution["state"] == "at_risk"
    assert result.resolution["utilization_percent"] == 79.2


def test_future_resolution_is_not_visible_in_historical_snapshot(workspace):
    as_of = datetime(2026, 8, 18, 13, 0, tzinfo=timezone.utc)

    result = _sla(workspace, "SUP-107", as_of)

    assert result.resolution["completed_at"] is None
    assert result.resolution["state"] == "within_target"


def test_rejects_snapshot_before_ticket_creation(workspace):
    as_of = datetime(2026, 8, 18, 11, 59, tzinfo=timezone.utc)

    with pytest.raises(ValueError, match="cannot predate ticket creation"):
        _sla(workspace, "SUP-107", as_of)
