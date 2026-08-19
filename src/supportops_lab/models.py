from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, Mapping, Optional, Tuple


@dataclass(frozen=True)
class TicketEvent:
    at: datetime
    kind: str
    actor: str
    note: str


@dataclass(frozen=True)
class Ticket:
    id: str
    title: str
    description: str
    requester_id: str
    channel: str
    created_at: datetime
    status: str
    category: str
    impact: str
    urgency: str
    security_flags: Tuple[str, ...]
    symptoms: Tuple[str, ...]
    events: Tuple[TicketEvent, ...]
    expected_priority: str
    expected_queue: str


@dataclass(frozen=True)
class KnowledgeArticle:
    id: str
    title: str
    category: str
    summary: str
    match_terms: Tuple[str, ...]
    steps: Tuple[str, ...]
    escalation_triggers: Tuple[str, ...]


@dataclass(frozen=True)
class DiagnosticCheck:
    id: str
    title: str
    instruction: str
    evidence_key: str
    expected: Any
    on_fail: str
    failure_note: str


@dataclass(frozen=True)
class Playbook:
    id: str
    title: str
    category: str
    checks: Tuple[DiagnosticCheck, ...]


@dataclass(frozen=True)
class DiagnosticSession:
    id: str
    ticket_id: str
    playbook_id: str
    started_at: datetime
    recorded_at: datetime
    observations: Mapping[str, Any]


@dataclass(frozen=True)
class QueueRule:
    category: str
    queue: str


@dataclass(frozen=True)
class Policy:
    reporting_as_of: datetime
    priority_matrix: Mapping[str, Mapping[str, str]]
    security_priority_overrides: Mapping[str, str]
    sla_hours: Mapping[str, Mapping[str, float]]
    queue_rules: Tuple[QueueRule, ...]


@dataclass(frozen=True)
class Workspace:
    policy: Policy
    tickets: Tuple[Ticket, ...]
    articles: Tuple[KnowledgeArticle, ...]
    playbooks: Tuple[Playbook, ...]
    diagnostic_sessions: Tuple[DiagnosticSession, ...]

    def article_index(self) -> Dict[str, KnowledgeArticle]:
        return {article.id: article for article in self.articles}

    def playbook_index(self) -> Dict[str, Playbook]:
        return {playbook.id: playbook for playbook in self.playbooks}

    def ticket_index(self) -> Dict[str, Ticket]:
        return {ticket.id: ticket for ticket in self.tickets}


@dataclass(frozen=True)
class TriageResult:
    ticket_id: str
    priority: str
    queue: str
    reasons: Tuple[str, ...]
    matched_articles: Tuple[Mapping[str, Any], ...]
    matches_expected: bool


@dataclass(frozen=True)
class SlaResult:
    ticket_id: str
    response: Mapping[str, Any]
    resolution: Mapping[str, Any]


@dataclass(frozen=True)
class DiagnosticResult:
    session_id: str
    ticket_id: str
    playbook_id: str
    status: str
    escalation_required: bool
    checks: Tuple[Mapping[str, Any], ...]
    next_action: Optional[str]
