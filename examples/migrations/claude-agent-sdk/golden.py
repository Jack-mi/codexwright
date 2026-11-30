"""Migrated behavior adapter for the Claude Agent SDK incident fixture.

Plain Python with no Claude Agent SDK and no codexwright import. A Codex SDK
workflow can call handle() and keep the old result contract.
"""


def classify(text):
    lowered = text.lower()
    if "outage" in lowered or "data loss" in lowered or "breach" in lowered:
        return "sev1", "Page on-call and open an incident channel"
    if "degraded" in lowered or "errors" in lowered:
        return "sev2", "Assign an owner and monitor"
    return "sev3", "Log and triage in the next standup"


def build_summary(text):
    clean = text.strip()
    if not clean:
        return "No incident details provided."
    summary = clean.split(". ")[0].strip()
    if not summary.endswith("."):
        summary += "."
    return summary


def handle(payload):
    clean = payload["incident"].strip()
    if not clean:
        return {
            "severity": "sev3",
            "summary": "No incident details provided.",
            "next_action": "Log and triage in the next standup",
        }
    severity, next_action = classify(clean)
    return {
        "severity": severity,
        "summary": build_summary(clean),
        "next_action": next_action,
    }
