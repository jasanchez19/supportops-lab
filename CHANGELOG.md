# Changelog

## 0.2.0 - 2026-08-19

- Prevent historical snapshots from including future tickets, events, resolutions, or completed diagnostic sessions.
- Validate ticket lifecycle states, event types, diagnostic timing, and ticket-to-playbook category alignment.
- Add searchable queue filters for priority, status, ownership, and SLA state.
- Expose check-by-check diagnostic instructions, observations, expectations, failure actions, and notes.
- Improve report metadata, table semantics, keyboard behavior, empty states, and mobile composition.
- Gate generated reports and reviewed screenshots against drift in CI.
- Deploy the report as a zero-login GitHub Pages demo after the Python 3.9 and 3.12 test matrix passes.

## 0.1.0 - 2026-08-19

- Initial synthetic service-desk lab with deterministic triage, SLA analysis, bounded diagnostics, audit timelines, and JSON, Markdown, and HTML reporting.
