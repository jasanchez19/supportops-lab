from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any, Dict, Iterable, List


def write_json(report: Dict[str, Any], path: Path) -> None:
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def _markdown_table(headers: Iterable[str], rows: Iterable[Iterable[Any]]) -> str:
    header_list = list(headers)
    output = ["| " + " | ".join(header_list) + " |", "| " + " | ".join("---" for _ in header_list) + " |"]
    output.extend("| " + " | ".join(str(value) for value in row) + " |" for row in rows)
    return "\n".join(output)


def render_markdown(report: Dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# Support operations report",
        "",
        f"Generated from synthetic data at `{report['metadata']['generated_as_of']}`.",
        "",
        "## Operating summary",
        "",
        _markdown_table(
            ["Measure", "Value"],
            [
                ("Tickets", summary["ticket_count"]),
                ("Open", summary["open_ticket_count"]),
                ("Resolved", summary["resolved_ticket_count"]),
                ("Triage agreement", f"{summary['triage_accuracy_percent']}%"),
                ("Response SLA breaches", summary["response_sla_breaches"]),
                ("Resolution SLA breaches", summary["resolution_sla_breaches"]),
                ("Tickets at risk", summary["tickets_at_risk"]),
                ("Mean resolution time", f"{summary['mean_resolution_hours']} hours"),
            ],
        ),
        "",
        "## Ticket queue",
        "",
        _markdown_table(
            ["Ticket", "Priority", "Queue", "Status", "Response", "Resolution", "Knowledge"],
            [
                (
                    ticket["id"],
                    ticket["priority"],
                    ticket["queue"],
                    ticket["status"],
                    ticket["sla"]["response"]["state"],
                    ticket["sla"]["resolution"]["state"],
                    ticket["knowledge_matches"][0]["article_id"] if ticket["knowledge_matches"] else "manual",
                )
                for ticket in report["tickets"]
            ],
        ),
        "",
        "## Diagnostic sessions",
        "",
        _markdown_table(
            ["Session", "Ticket", "Playbook", "Status", "Escalation", "Next action"],
            [
                (
                    item["session_id"],
                    item["ticket_id"],
                    item["playbook_id"],
                    item["status"],
                    "yes" if item["escalation_required"] else "no",
                    item["next_action"] or "none",
                )
                for item in report["diagnostics"]
            ],
        ),
        "",
        "## Audit notes",
        "",
        "- Priorities come from the public impact-and-urgency matrix plus explicit security overrides.",
        "- SLA measurements use elapsed clock hours and a fixed report timestamp for reproducibility.",
        "- Knowledge matches use visible ticket terms; they do not replace technician judgment.",
        "- Every ticket, requester, event, observation, and result in this report is synthetic.",
        "",
    ]
    return "\n".join(lines)


def write_markdown(report: Dict[str, Any], path: Path) -> None:
    path.write_text(render_markdown(report), encoding="utf-8")


def _e(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _state_label(state: str) -> str:
    return state.replace("_", " ").title()


def _status_class(state: str) -> str:
    if state in {"met", "within_target", "completed", "resolved"}:
        return "good"
    if state in {"at_risk", "needs_attention", "waiting", "in_progress"}:
        return "warn"
    if state in {"breached", "escalated", "failed"}:
        return "bad"
    return "neutral"


def _distribution_items(distribution: Dict[str, int]) -> str:
    return "".join(
        f'<span class="distribution-item"><b>{_e(value)}</b> {_e(label)}</span>'
        for label, value in distribution.items()
    )


def _ticket_rows(tickets: List[Dict[str, Any]]) -> str:
    rows = []
    for ticket in tickets:
        response = ticket["sla"]["response"]["state"]
        resolution = ticket["sla"]["resolution"]["state"]
        knowledge = ticket["knowledge_matches"][0]["article_id"] if ticket["knowledge_matches"] else "Manual review"
        rows.append(
            "".join(
                [
                    '<tr>',
                    f'<td data-label="Ticket"><div class="ticket-cell"><a href="#{_e(ticket["id"])}">{_e(ticket["id"])}</a><span>{_e(ticket["title"])}</span></div></td>',
                    f'<td data-label="Priority"><strong class="priority {_e(ticket["priority"].lower())}">{_e(ticket["priority"])}</strong></td>',
                    f'<td data-label="Queue">{_e(ticket["queue"])}</td>',
                    f'<td data-label="Response"><span class="state {_status_class(response)}">{_e(_state_label(response))}</span></td>',
                    f'<td data-label="Resolution"><span class="state {_status_class(resolution)}">{_e(_state_label(resolution))}</span></td>',
                    f'<td data-label="Knowledge"><code>{_e(knowledge)}</code></td>',
                    '</tr>',
                ]
            )
        )
    return "".join(rows)


def _ticket_details(tickets: List[Dict[str, Any]]) -> str:
    blocks = []
    for ticket in tickets:
        reasons = "".join(f"<li>{_e(reason)}</li>" for reason in ticket["triage_reasons"])
        timeline = "".join(
            f'<li><time>{_e(event["at"])}</time><div><strong>{_e(_state_label(event["kind"]))}</strong><p>{_e(event["note"])}</p><small>{_e(event["actor"])}</small></div></li>'
            for event in ticket["timeline"]
        )
        article_links = "".join(
            f'<li><code>{_e(item["article_id"])}</code> {_e(item["title"])} <small>{_e(", ".join(item["matched_terms"]))}</small></li>'
            for item in ticket["knowledge_matches"]
        ) or "<li>No deterministic match; assign manual investigation.</li>"
        blocks.append(
            f'''
            <details class="ticket-detail" id="{_e(ticket['id'])}">
              <summary>
                <span><b>{_e(ticket['id'])}</b> {_e(ticket['title'])}</span>
                <span class="summary-meta"><strong class="priority {_e(ticket['priority'].lower())}">{_e(ticket['priority'])}</strong> {_e(ticket['queue'])}</span>
              </summary>
              <div class="detail-grid">
                <section>
                  <h3>Triage decision</h3>
                  <ul>{reasons}</ul>
                  <h3>Knowledge matches</h3>
                  <ul class="knowledge-list">{article_links}</ul>
                </section>
                <section>
                  <h3>Audit timeline</h3>
                  <ol class="timeline">{timeline}</ol>
                </section>
              </div>
            </details>'''
        )
    return "".join(blocks)


def _diagnostic_rows(diagnostics: List[Dict[str, Any]]) -> str:
    rows = []
    for item in diagnostics:
        rows.append(
            f'''
            <article class="diagnostic-row">
              <div><code>{_e(item['session_id'])}</code><h3>{_e(item['playbook_id'])}</h3><p>{_e(item['ticket_id'])}</p></div>
              <span class="state {_status_class(item['status'])}">{_e(_state_label(item['status']))}</span>
              <p>{_e(item['next_action'] or 'All recorded checks matched the expected evidence.')}</p>
            </article>'''
        )
    return "".join(rows)


def render_html(report: Dict[str, Any]) -> str:
    summary = report["summary"]
    attention = summary["response_sla_breaches"] + summary["resolution_sla_breaches"] + summary["tickets_at_risk"]
    escalation_count = summary["diagnostic_escalations"]
    escalation_phrase = (
        "1 diagnostic session requires escalation."
        if escalation_count == 1
        else f"{escalation_count} diagnostic sessions require escalation."
    )
    status_sentence = (
        f"{summary['open_ticket_count']} open tickets. {attention} SLA signals need attention. "
        f"{escalation_phrase}"
    )
    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light">
  <title>SupportOps Lab report</title>
  <style>
    :root {{
      --ink: #102236;
      --muted: #536579;
      --paper: #f7f4ed;
      --surface: #fffdf8;
      --line: #cbd3d8;
      --navy: #0d2a42;
      --blue: #166284;
      --cyan: #bde7e4;
      --good: #1f6b50;
      --good-bg: #ddefe6;
      --warn: #815114;
      --warn-bg: #f7e4bb;
      --bad: #9a332b;
      --bad-bg: #f5d6cf;
      --focus: #f09a2a;
      --shadow: 0 14px 38px rgba(13, 42, 66, .10);
    }}
    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; }}
    body {{ margin: 0; color: var(--ink); background: var(--paper); font: 16px/1.55 "Avenir Next", Avenir, "Segoe UI", sans-serif; }}
    ::selection {{ background: var(--cyan); color: var(--navy); }}
    :focus-visible {{ outline: 3px solid var(--focus); outline-offset: 3px; }}
    a {{ color: var(--blue); text-decoration-thickness: .08em; text-underline-offset: .18em; }}
    code {{ font: .86em/1.3 "SFMono-Regular", Consolas, monospace; background: #e8edf0; border-radius: .25rem; padding: .14rem .32rem; }}
    .topbar {{ background: var(--navy); color: #f7fbff; border-bottom: 5px solid var(--focus); }}
    .topbar-inner {{ width: min(1180px, calc(100% - 40px)); margin: auto; padding: 54px 0 46px; display: grid; grid-template-columns: 1.35fr .65fr; gap: 48px; align-items: end; }}
    h1, h2, h3, p {{ margin-top: 0; }}
    h1 {{ max-width: 12ch; margin-bottom: 20px; font: 650 clamp(2.7rem, 7vw, 5.4rem)/.92 "Avenir Next", Avenir, sans-serif; letter-spacing: -.04em; }}
    .lede {{ max-width: 65ch; color: #d7e6ef; font-size: 1.12rem; }}
    .asof {{ border-top: 1px solid #527087; padding-top: 18px; color: #d7e6ef; }}
    .asof strong {{ display: block; margin-bottom: 4px; color: white; font-size: 1.1rem; }}
    main {{ width: min(1180px, calc(100% - 40px)); margin: auto; }}
    .status-band {{ margin: 34px 0 50px; padding: 24px 26px; background: var(--cyan); border: 1px solid #8cc8c5; box-shadow: var(--shadow); display: flex; justify-content: space-between; gap: 24px; align-items: center; }}
    .status-band p {{ margin: 0; font-size: clamp(1.1rem, 2.3vw, 1.55rem); font-weight: 600; letter-spacing: -.02em; }}
    .status-band small {{ max-width: 30ch; color: #315c61; text-align: right; }}
    .section-heading {{ display: grid; grid-template-columns: 1fr 1fr; gap: 36px; align-items: end; margin: 70px 0 22px; }}
    h2 {{ margin-bottom: 0; font-size: clamp(1.8rem, 4vw, 3.2rem); line-height: 1.02; letter-spacing: -.035em; }}
    .section-heading p {{ margin: 0; max-width: 65ch; color: var(--muted); }}
    .distribution {{ padding: 16px 0; border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); display: flex; flex-wrap: wrap; gap: 10px 28px; color: var(--muted); }}
    .distribution-item b {{ color: var(--ink); font-variant-numeric: tabular-nums; }}
    .table-wrap {{ overflow-x: auto; background: var(--surface); box-shadow: var(--shadow); }}
    table {{ width: 100%; border-collapse: collapse; min-width: 880px; }}
    th {{ padding: 14px 16px; text-align: left; color: #d7e6ef; background: var(--navy); font-size: .74rem; letter-spacing: .08em; text-transform: uppercase; }}
    td {{ padding: 18px 16px; border-bottom: 1px solid var(--line); vertical-align: top; }}
    tr:last-child td {{ border-bottom: 0; }}
    tbody tr:hover {{ background: #f1f5f4; }}
    td:first-child {{ min-width: 260px; }}
    .ticket-cell span {{ display: block; margin-top: 3px; color: var(--muted); font-size: .9rem; }}
    .priority {{ display: inline-block; min-width: 2.25rem; text-align: center; font-variant-numeric: tabular-nums; }}
    .priority.p1 {{ color: var(--bad); }} .priority.p2 {{ color: #80511b; }} .priority.p3 {{ color: var(--blue); }} .priority.p4 {{ color: var(--muted); }}
    .state {{ display: inline-flex; align-items: center; min-height: 1.8rem; padding: .25rem .58rem; border-radius: 2rem; font-size: .78rem; font-weight: 700; white-space: nowrap; }}
    .state.good {{ color: var(--good); background: var(--good-bg); }}
    .state.warn {{ color: var(--warn); background: var(--warn-bg); }}
    .state.bad {{ color: var(--bad); background: var(--bad-bg); }}
    .state.neutral {{ color: var(--muted); background: #e8edf0; }}
    .ticket-list {{ border-top: 1px solid var(--line); }}
    .ticket-detail {{ border-bottom: 1px solid var(--line); scroll-margin-top: 18px; }}
    .ticket-detail summary {{ cursor: pointer; list-style: none; padding: 22px 4px; display: flex; justify-content: space-between; gap: 24px; align-items: center; }}
    .ticket-detail summary::-webkit-details-marker {{ display: none; }}
    .ticket-detail summary > span:first-child::before {{ content: "+"; display: inline-block; width: 1.5rem; color: var(--blue); font-size: 1.3rem; }}
    .ticket-detail[open] summary > span:first-child::before {{ content: "−"; }}
    .summary-meta {{ display: flex; gap: 18px; color: var(--muted); white-space: nowrap; }}
    .detail-grid {{ padding: 8px 0 34px 32px; display: grid; grid-template-columns: .85fr 1.15fr; gap: 56px; }}
    .detail-grid h3 {{ margin: 24px 0 9px; font-size: 1rem; }}
    .detail-grid ul {{ margin: 0; padding-left: 20px; }}
    .knowledge-list small {{ display: block; color: var(--muted); }}
    .timeline {{ margin: 0; padding: 0; list-style: none; }}
    .timeline li {{ display: grid; grid-template-columns: 150px 1fr; gap: 18px; padding: 0 0 18px; }}
    .timeline time {{ color: var(--muted); font: .75rem/1.45 "SFMono-Regular", Consolas, monospace; }}
    .timeline p {{ margin: 3px 0; }} .timeline small {{ color: var(--muted); }}
    .diagnostics {{ background: var(--navy); color: #f7fbff; margin: 74px calc(50% - 50vw) 0; padding: 62px max(20px, calc((100vw - 1180px) / 2)); }}
    .diagnostics .section-heading {{ margin-top: 0; }}
    .diagnostics .section-heading p {{ color: #c4d8e4; }}
    .diagnostic-row {{ display: grid; grid-template-columns: 1fr auto 1.2fr; gap: 28px; align-items: center; padding: 22px 0; border-top: 1px solid #44647d; }}
    .diagnostic-row:last-child {{ border-bottom: 1px solid #44647d; }}
    .diagnostic-row h3 {{ margin: 7px 0 2px; }} .diagnostic-row p {{ margin: 0; color: #c4d8e4; }}
    .diagnostic-row code {{ color: #cdeeed; background: #173b55; }}
    footer {{ padding: 38px 0 58px; color: var(--muted); font-size: .9rem; }}
    @media (max-width: 760px) {{
      .topbar-inner, .section-heading {{ grid-template-columns: 1fr; gap: 24px; }}
      .topbar-inner {{ padding: 42px 0 34px; }}
      h1 {{ font-size: clamp(2.8rem, 16vw, 4.4rem); }}
      .status-band {{ align-items: flex-start; flex-direction: column; }}
      .status-band small {{ text-align: left; }}
      .table-wrap {{ overflow: visible; box-shadow: none; }}
      table, tbody, tr, td {{ display: block; min-width: 0; }}
      thead {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }}
      tr {{ margin-bottom: 16px; padding: 15px 16px; background: var(--surface); box-shadow: 0 8px 24px rgba(13, 42, 66, .08); }}
      td {{ padding: 8px 0; border: 0; display: grid; grid-template-columns: 94px 1fr; gap: 10px; }}
      td::before {{ content: attr(data-label); color: var(--muted); font-size: .75rem; letter-spacing: .05em; text-transform: uppercase; }}
      td:first-child {{ min-width: 0; }}
      .ticket-cell {{ min-width: 0; }}
      .ticket-detail summary {{ align-items: flex-start; flex-direction: column; }}
      .summary-meta {{ padding-left: 1.5rem; }}
      .detail-grid {{ grid-template-columns: 1fr; gap: 12px; padding-left: 0; }}
      .timeline li {{ grid-template-columns: 1fr; gap: 5px; }}
      .diagnostic-row {{ grid-template-columns: 1fr; gap: 12px; }}
    }}
    @media (prefers-reduced-motion: reduce) {{ html {{ scroll-behavior: auto; }} }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <div>
        <h1>Support operations, under evidence.</h1>
        <p class="lede">A reproducible service-desk review of ticket priority, ownership, diagnostic decisions, SLA state, and resolution history.</p>
      </div>
      <p class="asof"><strong>Synthetic operations snapshot</strong>Fixed at {_e(report['metadata']['generated_as_of'])}<br>Elapsed clock-hour SLA policy</p>
    </div>
  </header>
  <main>
    <section class="status-band" aria-label="Current operating status">
      <p>{_e(status_sentence)}</p>
      <small>{_e(summary['triage_accuracy_percent'])}% agreement with the seeded triage expectations.</small>
    </section>

    <div class="section-heading">
      <h2>Queue position</h2>
      <p>The table keeps the operating decision and its evidence together: assigned priority, owning queue, SLA state, and the first matching knowledge article.</p>
    </div>
    <div class="distribution" aria-label="Priority distribution">{_distribution_items(summary['priority_distribution'])}</div>
    <div class="table-wrap">
      <table>
        <thead><tr><th>Ticket</th><th>Priority</th><th>Queue</th><th>Response</th><th>Resolution</th><th>Knowledge</th></tr></thead>
        <tbody>{_ticket_rows(report['tickets'])}</tbody>
      </table>
    </div>

    <div class="section-heading">
      <h2>Decision record</h2>
      <p>Open a ticket to inspect the matrix decision, security override, routing rule, knowledge match, and chronological audit trail.</p>
    </div>
    <div class="ticket-list">{_ticket_details(report['tickets'])}</div>

    <section class="diagnostics">
      <div class="section-heading">
        <h2>Diagnostic evidence</h2>
        <p>Each session stops when evidence is missing or a safety boundary requires escalation. Recorded observations stay separate from instructions.</p>
      </div>
      {_diagnostic_rows(report['diagnostics'])}
    </section>
    <footer>Generated offline from synthetic tickets, policies, knowledge articles, playbooks, and observations. No customer or employer records are included.</footer>
  </main>
</body>
</html>
'''


def write_html(report: Dict[str, Any], path: Path) -> None:
    path.write_text(render_html(report), encoding="utf-8")


def write_reports(report: Dict[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    write_json(report, output_dir / "support-report.json")
    write_markdown(report, output_dir / "support-report.md")
    write_html(report, output_dir / "support-report.html")
