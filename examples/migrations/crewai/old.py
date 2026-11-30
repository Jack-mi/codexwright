"""CrewAI-shaped ticket triage used as a migration fixture.

This file simulates the parts of CrewAI the example relies on. It has no
CrewAI dependency and is not a CrewAI compatibility layer.
"""

URGENT = ("outage", "breach", "down", "data loss")
HIGH = ("billing", "refund", "locked out")
LOW = ("question", "how do i", "docs")


class Agent:
    def __init__(self, role, goal):
        self.role = role
        self.goal = goal


class Task:
    def __init__(self, description, agent, expected_output):
        self.description = description
        self.agent = agent
        self.expected_output = expected_output

    def execute(self, ticket):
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


class Crew:
    def __init__(self, agents, tasks):
        self.agents = agents
        self.tasks = tasks

    def kickoff(self, inputs):
        ticket = inputs["ticket"]
        result = None
        for task in self.tasks:
            result = task.execute(ticket)
        return result


_agent = Agent(role="Support triager", goal="Assign a priority and explain it")
_task = Task(
    description="Classify the ticket by the first matching keyword group",
    agent=_agent,
    expected_output="A priority and a one-line reason",
)
_crew = Crew(agents=[_agent], tasks=[_task])


def handle(payload):
    return _crew.kickoff({"ticket": payload["ticket"]})
