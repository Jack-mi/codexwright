"""Migrated behavior adapter for the CrewAI ticket-triage fixture.

Plain Python with no CrewAI and no codexwright import. A Codex SDK workflow can
call handle() and keep the old output contract.
"""

URGENT = ("outage", "breach", "down", "data loss")
HIGH = ("billing", "refund", "locked out")
LOW = ("question", "how do i", "docs")


def triage(ticket):
    text = ticket.strip().lower()
    if not text:
        return {"priority": "normal", "reason": "empty ticket defaults to normal"}
    for word in URGENT:
        if word in text:
            return {"priority": "urgent", "reason": "matched " + word}
    for word in HIGH:
        if word in text:
            return {"priority": "high", "reason": "matched " + word}
    for word in LOW:
        if word in text:
            return {"priority": "low", "reason": "matched " + word}
    return {"priority": "normal", "reason": "no priority keyword"}


def handle(payload):
    return triage(payload["ticket"])
