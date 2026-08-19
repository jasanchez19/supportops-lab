from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, List, Mapping, Sequence, Tuple

from .lifecycle import EVENT_KINDS
from .models import (
    DiagnosticCheck,
    DiagnosticSession,
    KnowledgeArticle,
    Playbook,
    Policy,
    QueueRule,
    Ticket,
    TicketEvent,
    Workspace,
)

IMPACTS = {"single_user", "team", "organization"}
URGENCIES = {"low", "normal", "high", "critical"}
PRIORITIES = {"P1", "P2", "P3", "P4"}
STATUSES = {"new", "in_progress", "waiting", "resolved"}
FAIL_ACTIONS = {"continue", "stop", "escalate"}


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"Missing required data file: {path.name}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {path.name}: {exc}") from exc


def _required(item: Mapping[str, Any], fields: Sequence[str], context: str) -> None:
    missing = [field for field in fields if field not in item]
    if missing:
        raise ValueError(f"{context} is missing fields: {', '.join(missing)}")


def _parse_time(value: str, context: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{context} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None:
        raise ValueError(f"{context} must include a timezone")
    return parsed.astimezone(timezone.utc)


def _unique(items: Iterable[Any], context: str) -> None:
    seen = set()
    duplicates = set()
    for item in items:
        if item in seen:
            duplicates.add(item)
        seen.add(item)
    if duplicates:
        raise ValueError(f"Duplicate {context}: {', '.join(sorted(duplicates))}")


def _load_policy(raw: Mapping[str, Any]) -> Policy:
    _required(
        raw,
        [
            "reporting_as_of",
            "priority_matrix",
            "security_priority_overrides",
            "sla_hours",
            "queue_rules",
        ],
        "policy",
    )
    matrix = raw["priority_matrix"]
    for impact in IMPACTS:
        if impact not in matrix:
            raise ValueError(f"Priority matrix is missing impact: {impact}")
        for urgency in URGENCIES:
            value = matrix[impact].get(urgency)
            if value not in PRIORITIES:
                raise ValueError(f"Invalid priority for {impact}/{urgency}: {value}")

    sla = raw["sla_hours"]
    for priority in PRIORITIES:
        targets = sla.get(priority, {})
        for target in ("response", "resolution"):
            value = targets.get(target)
            if not isinstance(value, (int, float)) or value <= 0:
                raise ValueError(f"SLA {priority}.{target} must be greater than zero")

    overrides = raw["security_priority_overrides"]
    invalid_overrides = [value for value in overrides.values() if value not in PRIORITIES]
    if invalid_overrides:
        raise ValueError("Security priority overrides must use P1-P4")

    rules = tuple(QueueRule(category=item["category"], queue=item["queue"]) for item in raw["queue_rules"])
    _unique((rule.category for rule in rules), "queue-rule categories")
    return Policy(
        reporting_as_of=_parse_time(raw["reporting_as_of"], "policy.reporting_as_of"),
        priority_matrix=matrix,
        security_priority_overrides=overrides,
        sla_hours=sla,
        queue_rules=rules,
    )


def _load_tickets(raw: Sequence[Mapping[str, Any]]) -> Tuple[Ticket, ...]:
    tickets: List[Ticket] = []
    required = [
        "id",
        "title",
        "description",
        "requester_id",
        "channel",
        "created_at",
        "status",
        "category",
        "impact",
        "urgency",
        "security_flags",
        "symptoms",
        "events",
        "expected_triage",
    ]
    for item in raw:
        context = f"ticket {item.get('id', '<unknown>')}"
        _required(item, required, context)
        if item["impact"] not in IMPACTS:
            raise ValueError(f"{context} has invalid impact: {item['impact']}")
        if item["urgency"] not in URGENCIES:
            raise ValueError(f"{context} has invalid urgency: {item['urgency']}")
        if item["status"] not in STATUSES:
            raise ValueError(f"{context} has invalid status: {item['status']}")
        expected = item["expected_triage"]
        _required(expected, ["priority", "queue"], f"{context}.expected_triage")
        if expected["priority"] not in PRIORITIES:
            raise ValueError(f"{context} has invalid expected priority")

        events = []
        for event in item["events"]:
            _required(event, ["at", "kind", "actor", "note"], f"{context} event")
            if event["kind"] not in EVENT_KINDS:
                raise ValueError(f"{context} has invalid event kind: {event['kind']}")
            events.append(
                TicketEvent(
                    at=_parse_time(event["at"], f"{context} event time"),
                    kind=event["kind"],
                    actor=event["actor"],
                    note=event["note"],
                )
            )
        if events != sorted(events, key=lambda event: event.at):
            raise ValueError(f"{context} events must be chronological")

        created_at = _parse_time(item["created_at"], f"{context}.created_at")
        if any(event.at < created_at for event in events):
            raise ValueError(f"{context} has an event before ticket creation")
        resolution_events = [event for event in events if event.kind == "resolved"]
        response_events = [event for event in events if event.kind == "first_response"]
        if len(response_events) > 1:
            raise ValueError(f"{context} may include only one first_response event")
        if len(resolution_events) > 1:
            raise ValueError(f"{context} may include only one resolved event")
        if item["status"] == "resolved" and len(resolution_events) != 1:
            raise ValueError(f"{context} resolved status requires one resolved event")
        if item["status"] != "resolved" and resolution_events:
            raise ValueError(f"{context} resolved event requires resolved status")

        tickets.append(
            Ticket(
                id=item["id"],
                title=item["title"],
                description=item["description"],
                requester_id=item["requester_id"],
                channel=item["channel"],
                created_at=created_at,
                status=item["status"],
                category=item["category"],
                impact=item["impact"],
                urgency=item["urgency"],
                security_flags=tuple(item["security_flags"]),
                symptoms=tuple(item["symptoms"]),
                events=tuple(events),
                expected_priority=expected["priority"],
                expected_queue=expected["queue"],
            )
        )
    _unique((ticket.id for ticket in tickets), "ticket IDs")
    return tuple(tickets)


def _load_articles(raw: Sequence[Mapping[str, Any]]) -> Tuple[KnowledgeArticle, ...]:
    articles = []
    for item in raw:
        _required(
            item,
            ["id", "title", "category", "summary", "match_terms", "steps", "escalation_triggers"],
            f"article {item.get('id', '<unknown>')}",
        )
        if not item["steps"]:
            raise ValueError(f"Article {item['id']} must include at least one step")
        articles.append(
            KnowledgeArticle(
                id=item["id"],
                title=item["title"],
                category=item["category"],
                summary=item["summary"],
                match_terms=tuple(term.lower() for term in item["match_terms"]),
                steps=tuple(item["steps"]),
                escalation_triggers=tuple(item["escalation_triggers"]),
            )
        )
    _unique((article.id for article in articles), "article IDs")
    return tuple(articles)


def _load_playbooks(raw: Sequence[Mapping[str, Any]]) -> Tuple[Playbook, ...]:
    playbooks = []
    for item in raw:
        _required(item, ["id", "title", "category", "checks"], f"playbook {item.get('id', '<unknown>')}")
        checks = []
        for check in item["checks"]:
            _required(
                check,
                ["id", "title", "instruction", "evidence_key", "expected", "on_fail", "failure_note"],
                f"playbook {item['id']} check",
            )
            if check["on_fail"] not in FAIL_ACTIONS:
                raise ValueError(f"Playbook {item['id']} has invalid on_fail action")
            checks.append(
                DiagnosticCheck(
                    id=check["id"],
                    title=check["title"],
                    instruction=check["instruction"],
                    evidence_key=check["evidence_key"],
                    expected=check["expected"],
                    on_fail=check["on_fail"],
                    failure_note=check["failure_note"],
                )
            )
        if not checks:
            raise ValueError(f"Playbook {item['id']} must include checks")
        _unique((check.id for check in checks), f"check IDs in {item['id']}")
        playbooks.append(
            Playbook(id=item["id"], title=item["title"], category=item["category"], checks=tuple(checks))
        )
    _unique((playbook.id for playbook in playbooks), "playbook IDs")
    return tuple(playbooks)


def _load_sessions(raw: Sequence[Mapping[str, Any]]) -> Tuple[DiagnosticSession, ...]:
    sessions = []
    for item in raw:
        _required(
            item,
            ["id", "ticket_id", "playbook_id", "started_at", "recorded_at", "observations"],
            f"diagnostic session {item.get('id', '<unknown>')}",
        )
        started_at = _parse_time(item["started_at"], f"session {item['id']}.started_at")
        recorded_at = _parse_time(item["recorded_at"], f"session {item['id']}.recorded_at")
        if recorded_at < started_at:
            raise ValueError(f"Session {item['id']} is recorded before it starts")
        sessions.append(
            DiagnosticSession(
                id=item["id"],
                ticket_id=item["ticket_id"],
                playbook_id=item["playbook_id"],
                started_at=started_at,
                recorded_at=recorded_at,
                observations=item["observations"],
            )
        )
    _unique((session.id for session in sessions), "diagnostic session IDs")
    return tuple(sessions)


def load_workspace(data_dir: Path) -> Workspace:
    """Load and validate the complete public data contract."""
    data_dir = Path(data_dir)
    policy = _load_policy(_read_json(data_dir / "policy.json"))
    tickets = _load_tickets(_read_json(data_dir / "tickets.json"))
    articles = _load_articles(_read_json(data_dir / "knowledge_base.json"))
    playbooks = _load_playbooks(_read_json(data_dir / "playbooks.json"))
    sessions = _load_sessions(_read_json(data_dir / "diagnostic_sessions.json"))

    ticket_ids = {ticket.id for ticket in tickets}
    ticket_index = {ticket.id: ticket for ticket in tickets}
    playbook_ids = {playbook.id for playbook in playbooks}
    playbook_index = {playbook.id: playbook for playbook in playbooks}
    queue_categories = {rule.category for rule in policy.queue_rules}
    article_categories = {article.category for article in articles}
    playbook_categories = {playbook.category for playbook in playbooks}

    for ticket in tickets:
        if ticket.category not in queue_categories:
            raise ValueError(f"Ticket {ticket.id} category has no queue rule: {ticket.category}")
        if ticket.expected_queue not in {rule.queue for rule in policy.queue_rules}:
            raise ValueError(f"Ticket {ticket.id} expected queue is not defined")
    for session in sessions:
        if session.ticket_id not in ticket_ids:
            raise ValueError(f"Session {session.id} references unknown ticket {session.ticket_id}")
        if session.playbook_id not in playbook_ids:
            raise ValueError(f"Session {session.id} references unknown playbook {session.playbook_id}")
        ticket = ticket_index[session.ticket_id]
        playbook = playbook_index[session.playbook_id]
        if session.started_at < ticket.created_at:
            raise ValueError(f"Session {session.id} starts before ticket creation")
        if session.recorded_at > policy.reporting_as_of:
            raise ValueError(f"Session {session.id} is recorded after the reporting snapshot")
        if playbook.category != ticket.category:
            raise ValueError(f"Session {session.id} playbook category does not match ticket")
    if not article_categories.issubset(queue_categories):
        raise ValueError("Every knowledge article category must have a queue rule")
    if not playbook_categories.issubset(queue_categories):
        raise ValueError("Every playbook category must have a queue rule")

    return Workspace(
        policy=policy,
        tickets=tickets,
        articles=articles,
        playbooks=playbooks,
        diagnostic_sessions=sessions,
    )
