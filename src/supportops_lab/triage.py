from __future__ import annotations

from typing import Any, Dict, List, Tuple

from .models import KnowledgeArticle, Policy, Ticket, TriageResult

PRIORITY_RANK = {"P1": 1, "P2": 2, "P3": 3, "P4": 4}


def _stronger_priority(left: str, right: str) -> str:
    return left if PRIORITY_RANK[left] <= PRIORITY_RANK[right] else right


def _match_articles(ticket: Ticket, articles: Tuple[KnowledgeArticle, ...]) -> Tuple[Dict[str, Any], ...]:
    haystack = " ".join((ticket.title, ticket.description, *ticket.symptoms)).lower()
    matches: List[Dict[str, Any]] = []
    for article in articles:
        matched_terms = [term for term in article.match_terms if term in haystack]
        if not matched_terms:
            continue
        category_bonus = 2 if article.category == ticket.category else 0
        score = len(matched_terms) + category_bonus
        matches.append(
            {
                "article_id": article.id,
                "title": article.title,
                "score": score,
                "matched_terms": matched_terms,
            }
        )
    matches.sort(key=lambda item: (-item["score"], item["article_id"]))
    return tuple(matches[:3])


def triage_ticket(
    ticket: Ticket,
    policy: Policy,
    articles: Tuple[KnowledgeArticle, ...],
) -> TriageResult:
    """Recommend priority, ownership queue, and bounded knowledge matches."""
    priority = policy.priority_matrix[ticket.impact][ticket.urgency]
    reasons = [f"Matrix result: {ticket.impact} impact + {ticket.urgency} urgency = {priority}."]

    for flag in ticket.security_flags:
        override = policy.security_priority_overrides.get(flag)
        if override:
            previous = priority
            priority = _stronger_priority(priority, override)
            reasons.append(
                f"Security flag {flag} requires {override}; priority changed from {previous} to {priority}."
            )

    queues = {rule.category: rule.queue for rule in policy.queue_rules}
    queue = queues[ticket.category]
    reasons.append(f"Category {ticket.category} routes to {queue}.")

    matched_articles = _match_articles(ticket, articles)
    if matched_articles:
        reasons.append(f"Matched {len(matched_articles)} knowledge article(s) using visible ticket terms.")
    else:
        reasons.append("No knowledge article matched; manual investigation is required.")

    return TriageResult(
        ticket_id=ticket.id,
        priority=priority,
        queue=queue,
        reasons=tuple(reasons),
        matched_articles=matched_articles,
        matches_expected=priority == ticket.expected_priority and queue == ticket.expected_queue,
    )

