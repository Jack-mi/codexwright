"""Claude Agent SDK-shaped incident summarizer used as a migration fixture.

This file simulates the SDK's query() message stream and the
ResultMessage.result convention with the standard library only. It has no
Claude Agent SDK dependency.
"""

import asyncio
import json


def summarize_incident(text):
    clean = text.strip()
    if not clean:
        return {
            "severity": "sev3",
            "summary": "No incident details provided.",
            "next_action": "Log and triage in the next standup",
        }
    lowered = clean.lower()
    if "outage" in lowered or "data loss" in lowered or "breach" in lowered:
        severity = "sev1"
        next_action = "Page on-call and open an incident channel"
    elif "degraded" in lowered or "errors" in lowered:
        severity = "sev2"
        next_action = "Assign an owner and monitor"
    else:
        severity = "sev3"
        next_action = "Log and triage in the next standup"
    summary = clean.split(". ")[0].strip()
    if not summary.endswith("."):
        summary += "."
    return {"severity": severity, "summary": summary, "next_action": next_action}


class ClaudeAgentOptions:
    def __init__(self, system_prompt=None, allowed_tools=None):
        self.system_prompt = system_prompt
        self.allowed_tools = allowed_tools or []


class AssistantMessage:
    def __init__(self, content):
        self.content = content


class ResultMessage:
    def __init__(self, result):
        self.result = result


async def query(prompt, options=None):
    options = options or ClaudeAgentOptions()
    yield AssistantMessage(
        content="Summarizing incident with: " + (options.system_prompt or "default")
    )
    yield ResultMessage(result=json.dumps(summarize_incident(prompt)))


async def _run(prompt, options):
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, ResultMessage):
            return json.loads(message.result)
    raise RuntimeError("query produced no ResultMessage")


def handle(payload):
    options = ClaudeAgentOptions(system_prompt="Summarize the incident.")
    return asyncio.run(_run(payload["incident"], options))
