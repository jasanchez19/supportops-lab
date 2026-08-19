# SupportOps Lab

SupportOps Lab is an offline service-desk operations project built around synthetic tickets. It turns
ticket intake into explainable priority, queue ownership, knowledge matches, SLA state, diagnostic
evidence, and an audit-ready report.

[Open the live operations report](https://jasanchez19.github.io/supportops-lab/) ·
[Inspect the passing CI workflow](https://github.com/jasanchez19/supportops-lab/actions/workflows/ci.yml)

The project does not connect to a ticketing platform or contain real support records. Its policies,
cases, requester IDs, technician labels, observations, and timelines were written for this repository.

![SupportOps Lab queue and SLA overview](docs/images/support-report-desktop-overview.png)

The report puts each operating decision beside the evidence behind it: priority, owning queue, SLA
state, knowledge match, diagnostic boundary, and chronological ticket history. Search and filters let
a reviewer isolate a priority, lifecycle state, queue, or SLA condition without installing the package.

## What the lab covers

The bundled workspace contains eight contrasting incidents:

- A suspected phishing message and possible account compromise
- A team-wide wireless DNS failure
- Recovery-safe response to critical disk pressure
- A verified account-lockout recovery
- Shared-workspace permissions awaiting owner approval
- An organization-wide HTTP 502 failure
- Dock and display isolation
- An unfamiliar successful sign-in notification

Each case moves through the same inspectable flow:

```mermaid
flowchart LR
  Ticket[Synthetic ticket] --> Validate[Contract validation]
  Policy[Priority and SLA policy] --> Triage[Priority and queue]
  Validate --> Triage
  Knowledge[Knowledge articles] --> Match[Visible term matching]
  Triage --> Match
  Playbook[Bounded playbook] --> Diagnose[Recorded observations]
  Diagnose --> Stop{Continue, stop, or escalate}
  Match --> Report[JSON, Markdown, and HTML report]
  Stop --> Report
```

## Quick start

With `uv`:

```bash
uv sync --extra dev
uv run supportops validate --data-dir data
uv run supportops analyze --data-dir data --output-dir reports
uv run supportops diagnose DS-002 --data-dir data
uv run pytest
uv run ruff check .
```

With a standard virtual environment:

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[dev]"
supportops validate --data-dir data
supportops analyze --data-dir data --output-dir reports
```

The analysis command writes:

- `reports/support-report.json` for automation and evidence inspection
- `reports/support-report.md` for repository review
- `reports/support-report.html` for a responsive operations view

## Seeded operating snapshot

The fixed report timestamp keeps CI output reproducible. The included data produces:

- 8 tickets across 6 support queues
- 100% agreement with the seeded triage expectations
- 2 late first responses and 2 open resolution breaches
- 6 diagnostic sessions: 2 completed, 2 escalated, 1 incomplete, and 1 needing attention
- 3.47-hour mean resolution time across the 3 resolved tickets

These figures describe the synthetic fixture, not production performance.

## Visual walkthrough

The same report adapts to a narrow screen without hiding queue ownership or SLA state. Diagnostic
sessions name the failed boundary and the exact reason a technician should continue, stop, or escalate.

<p align="center">
  <img src="docs/images/support-report-mobile-overview.png" alt="SupportOps Lab mobile queue view" width="30%">
  <img src="docs/images/support-report-diagnostics.png" alt="SupportOps Lab diagnostic evidence section" width="65%">
</p>

## Explainable decisions

Priority starts with the public impact-and-urgency matrix in `data/policy.json`. Explicit security
flags may raise the priority, but they cannot lower it. Categories map to named queues in the same
policy file.

Knowledge articles match only visible ticket terms. The report includes the terms that matched, so a
technician can reject a weak recommendation. No semantic model or hidden API is involved.

Diagnostic playbooks are ordered checks with one of three failure actions:

- `continue` records the failure and gathers the next piece of evidence
- `stop` blocks a risky or premature action
- `escalate` ends the playbook with the failed boundary and a specific handoff

See [`docs/operating-model.md`](docs/operating-model.md) and
[`docs/diagnostic-method.md`](docs/diagnostic-method.md) for the complete rules.

Historical analysis is bounded by `--as-of`. Tickets, events, resolutions, and completed diagnostic
sessions after that timestamp are excluded rather than leaking future state into the snapshot.

## Data contracts

| File | Purpose |
| --- | --- |
| `data/policy.json` | Priority matrix, security overrides, queue routing, SLA targets, report time |
| `data/tickets.json` | Ticket intake, status, seeded expectation, and chronological audit events |
| `data/knowledge_base.json` | Match terms, technician steps, and escalation triggers |
| `data/playbooks.json` | Ordered diagnostic checks and safety boundaries |
| `data/diagnostic_sessions.json` | Timestamped observations linked to tickets and playbooks |

Validation rejects duplicate IDs, missing fields, broken references, invalid lifecycle states,
unknown event kinds, incomplete priority or SLA policies, non-chronological events, mismatched
ticket/playbook categories, and diagnostic or ticket events outside their valid time boundaries.

## Repository map

```text
data/                    Synthetic operating data and policy
docs/                    Architecture and decision methods
reports/                 Reproducible sample reports
scripts/audit_public.py  Secret, privacy, and scope scan
src/supportops_lab/      Loader, triage, diagnostics, SLA, reporting, and CLI
tests/                   Contract, workflow, security, report, and CLI tests
```

## Quality and privacy gates

```bash
uv run ruff check .
uv run pytest
uv run supportops validate --data-dir data
uv run supportops analyze --data-dir data --output-dir reports
uv run python scripts/audit_public.py
uv run python scripts/check_visual_manifest.py
uv build
gitleaks detect --source . --no-banner --redact
```

GitHub Actions runs lint, tests, validation, deterministic report regeneration, visual-manifest
verification, the public-scope audit, and package builds on Python 3.9 and 3.12. A live report deploys
to GitHub Pages only after both test jobs pass.

## What this demonstrates

- Service-desk prioritization, queue ownership, SLA review, and escalation judgment
- Safe diagnostic sequencing that separates observations from proposed actions
- Knowledge-management design with visible, rejectable matching evidence
- Chronological incident records and reproducible operating metrics
- Python packaging, typed modules, CLI design, tests, CI, and responsive reporting
- Privacy-safe public documentation built without customer or employer records

## Limits

The fixture is small, and its seeded expectations are part of the same public dataset as the rules.
That makes the agreement check useful for regression testing, not an independent accuracy study.
Elapsed clock hours are simpler than a real service calendar. Term matching can miss paraphrases and
should never approve access changes, destructive cleanup, or production restarts on its own.

A production deployment would add authenticated intake, business-hour calendars, change approvals,
asset and identity integrations, role-based access, encrypted audit storage, and calibrated reporting
against a real service catalog.

## License

MIT
