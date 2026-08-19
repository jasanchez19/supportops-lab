from __future__ import annotations

from datetime import datetime
from typing import Tuple

from .models import Ticket, TicketEvent

EVENT_KINDS = {"first_response", "triaged", "escalated", "waiting", "resolved"}


def events_as_of(ticket: Ticket, as_of: datetime) -> Tuple[TicketEvent, ...]:
    """Return only ticket events that were known at the snapshot time."""
    return tuple(event for event in ticket.events if event.at <= as_of)


def status_as_of(ticket: Ticket, as_of: datetime) -> str:
    """Derive lifecycle state from the last visible status-changing event."""
    visible = events_as_of(ticket, as_of)
    if any(event.kind == "resolved" for event in visible):
        return "resolved"
    if visible and visible[-1].kind == "waiting":
        return "waiting"
    if visible:
        return "in_progress"
    return "new"
