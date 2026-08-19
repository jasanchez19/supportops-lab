from dataclasses import replace

from supportops_lab.triage import triage_ticket


def test_security_override_promotes_priority(workspace):
    ticket = workspace.ticket_index()["SUP-101"]
    result = triage_ticket(ticket, workspace.policy, workspace.articles)

    assert result.priority == "P1"
    assert result.queue == "Security Operations"
    assert result.matches_expected is True
    assert any("Security flag" in reason for reason in result.reasons)


def test_article_matching_is_visible_and_ranked(workspace):
    ticket = workspace.ticket_index()["SUP-102"]
    result = triage_ticket(ticket, workspace.policy, workspace.articles)

    assert result.matched_articles[0]["article_id"] == "KB-NET-001"
    assert "wireless" in result.matched_articles[0]["matched_terms"]


def test_unmatched_ticket_requires_manual_investigation(workspace):
    ticket = replace(
        workspace.ticket_index()["SUP-107"],
        title="Unclassified issue",
        description="No known diagnostic phrase is present.",
        symptoms=("unknown symptom",),
    )
    result = triage_ticket(ticket, workspace.policy, workspace.articles)

    assert result.matched_articles == ()
    assert result.reasons[-1] == "No knowledge article matched; manual investigation is required."

