from supportops_lab.diagnostics import run_diagnostic_session


def _run(workspace, session_id):
    session = next(item for item in workspace.diagnostic_sessions if item.id == session_id)
    return run_diagnostic_session(session, workspace.playbook_index()[session.playbook_id])


def test_phishing_session_stops_at_escalation_boundary(workspace):
    result = _run(workspace, "DS-001")
    assert result.status == "escalated"
    assert result.escalation_required is True
    assert result.checks[-1]["check_id"] == "link-opened"


def test_dns_failure_preserves_later_direct_ip_check(workspace):
    result = _run(workspace, "DS-002")
    assert result.status == "needs_attention"
    assert [check["status"] for check in result.checks][-2:] == ["failed", "passed"]
    assert result.escalation_required is False


def test_missing_observation_stops_as_incomplete(workspace):
    result = _run(workspace, "DS-003")
    assert result.status == "incomplete"
    assert result.checks[-1]["status"] == "not_recorded"
    assert "backup" in result.next_action.lower()


def test_complete_lockout_workflow_passes(workspace):
    result = _run(workspace, "DS-004")
    assert result.status == "completed"
    assert all(check["status"] == "passed" for check in result.checks)
    assert result.next_action is None


def test_check_results_preserve_failure_actions(workspace):
    result = _run(workspace, "DS-002")

    dns_check = next(check for check in result.checks if check["check_id"] == "dns-state")
    assert dns_check["failure_action"] == "continue"
