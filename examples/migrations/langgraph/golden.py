"""Migrated behavior adapter for the LangGraph research-note fixture.

Plain Python with no LangGraph and no codexwright import. A Codex SDK workflow
can call handle() and keep the old state contract.
"""


def classify(request):
    text = request.strip().lower()
    if "pricing" in text or "price" in text:
        topic = "pricing"
    elif "churn" in text or "retention" in text:
        topic = "retention"
    else:
        topic = "general"
    if "love" in text or "great" in text:
        stance = "positive"
    elif "broken" in text or "angry" in text or "hate" in text:
        stance = "negative"
    else:
        stance = "neutral"
    return topic, stance


def summarize(request, topic, stance):
    return [
        "topic:" + topic,
        "stance:" + stance,
        "words:" + str(len(request.split())),
    ]


def handle(payload):
    request = payload["request"]
    topic, stance = classify(request)
    bullets = [] if not request.strip() else summarize(request, topic, stance)
    return {
        "request": request,
        "topic": topic,
        "stance": stance,
        "bullets": bullets,
    }
