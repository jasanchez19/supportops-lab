# Operating model

## Priority

The matrix combines affected scope with time sensitivity:

- Impact: `single_user`, `team`, or `organization`
- Urgency: `low`, `normal`, `high`, or `critical`
- Result: `P1` through `P4`

Security flags may raise a matrix result. The analyzer always chooses the stronger priority and records
both the base result and the override in the ticket's decision log.

## Queue ownership

Each category has one owning queue. The rule is intentionally direct so an audit can identify missing
or duplicated ownership. Validation fails when a ticket, article, or playbook uses a category without
a queue rule.

## SLA state

The sample policy measures elapsed clock hours. Response time ends at the first `first_response` event;
resolution time ends at the first `resolved` event. An open target is:

- `within_target` below 75% of the allowed time
- `at_risk` from 75% through the deadline
- `breached` after the deadline

A completed target is either `met` or `breached`. The generated report uses the fixed timestamp in
`data/policy.json`, so the fixture does not change as a wall clock advances.

When a caller supplies `--as-of`, the analyzer excludes tickets created later, ticket events recorded
later, and diagnostic sessions completed later. Status is derived from the last visible lifecycle
event, so an earlier snapshot cannot inherit a future resolution or waiting state.

## Audit history

Ticket events must be chronological and may not predate ticket creation. Each event records a generic
actor label, timestamp, type, and decision note. The report shows this history next to the triage and
knowledge evidence instead of separating the metric from the work that produced it.

Resolved status requires exactly one resolution event, an open status may not contain one, and each
ticket may contain only one first-response event. Diagnostic sessions must start after ticket creation,
finish no earlier than they start, and use a playbook from the ticket's category.

## Expected triage

Each synthetic ticket includes an expected priority and queue. Agreement catches policy regressions,
but it is not an independent accuracy measurement because the expectations and rules share the same
fixture authorship.
