from supportops_lab.analysis import analyze_workspace


def test_summary_matches_seeded_operating_snapshot(workspace):
    report = analyze_workspace(workspace)
    summary = report["summary"]

    assert summary["ticket_count"] == 8
    assert summary["open_ticket_count"] == 5
    assert summary["triage_accuracy_percent"] == 100.0
    assert summary["response_sla_breaches"] == 2
    assert summary["resolution_sla_breaches"] == 2
    assert summary["mean_resolution_hours"] == 3.47
    assert summary["diagnostic_escalations"] == 2


def test_ticket_row_keeps_decision_and_timeline_together(workspace):
    report = analyze_workspace(workspace)
    ticket = next(item for item in report["tickets"] if item["id"] == "SUP-101")

    assert ticket["priority"] == "P1"
    assert ticket["knowledge_matches"][0]["article_id"] == "KB-SEC-001"
    assert ticket["timeline"][0]["kind"] == "first_response"
    assert ticket["sla"]["resolution"]["state"] == "breached"

