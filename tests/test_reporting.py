import json

from supportops_lab.analysis import analyze_workspace
from supportops_lab.reporting import render_html, render_markdown, write_reports


def test_html_is_responsive_and_semantic(workspace):
    rendered = render_html(analyze_workspace(workspace))

    assert '<meta name="viewport"' in rendered
    assert '<meta name="description"' in rendered
    assert "@media (max-width: 760px)" in rendered
    assert "prefers-reduced-motion" in rendered
    assert '<caption class="sr-only">' in rendered
    assert '<th scope="col">' in rendered
    assert 'id="queue-search"' in rendered
    assert 'id="priority-filter"' in rendered
    assert 'id="sla-filter"' in rendered
    assert '<details class="ticket-detail"' in rendered
    assert '<details class="diagnostic-row"' in rendered
    assert "Failure action" in rendered
    assert "Synthetic operations snapshot" in rendered


def test_html_escapes_ticket_content(workspace):
    report = analyze_workspace(workspace)
    report["tickets"][0]["title"] = '<script>alert("x")</script>'

    rendered = render_html(report)
    assert "<script>alert" not in rendered
    assert "&lt;script&gt;" in rendered


def test_markdown_contains_operating_and_audit_sections(workspace):
    rendered = render_markdown(analyze_workspace(workspace))
    assert "## Operating summary" in rendered
    assert "## Ticket queue" in rendered
    assert "## Diagnostic sessions" in rendered
    assert "## Audit notes" in rendered


def test_write_reports_creates_all_formats(workspace, tmp_path):
    report = analyze_workspace(workspace)
    write_reports(report, tmp_path)

    assert (tmp_path / "support-report.html").exists()
    assert (tmp_path / "support-report.md").exists()
    loaded = json.loads((tmp_path / "support-report.json").read_text())
    assert loaded["summary"] == report["summary"]
