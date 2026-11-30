"""LangGraph-shaped research-note graph used as a migration fixture.

This file simulates a tiny StateGraph with nodes and a conditional edge. It has
no LangGraph dependency and is not a LangGraph compatibility layer.
"""

START = "__start__"
END = "__end__"


class StateGraph:
    def __init__(self, state_schema=None):
        self.state_schema = state_schema
        self.nodes = {}
        self.edges = {}
        self.branches = {}

    def add_node(self, name, action):
        self.nodes[name] = action
        return self

    def add_edge(self, source, target):
        self.edges[source] = target
        return self

    def add_conditional_edges(self, source, router, mapping):
        self.branches[source] = (router, mapping)
        return self

    def compile(self):
        return CompiledGraph(self)


class CompiledGraph:
    def __init__(self, graph):
        self.graph = graph

    def invoke(self, state):
        state = dict(state)
        current = START
        steps = 0
        while current != END:
            steps += 1
            if steps > 50:
                raise RuntimeError("graph did not terminate")
            action = self.graph.nodes.get(current)
            if action is not None:
                action(state)
            if current in self.graph.branches:
                router, mapping = self.graph.branches[current]
                current = mapping[router(state)]
            else:
                current = self.graph.edges.get(current, END)
        return state


def classify(state):
    text = state["request"].strip().lower()
    if "pricing" in text or "price" in text:
        state["topic"] = "pricing"
    elif "churn" in text or "retention" in text:
        state["topic"] = "retention"
    else:
        state["topic"] = "general"
    if "love" in text or "great" in text:
        state["stance"] = "positive"
    elif "broken" in text or "angry" in text or "hate" in text:
        state["stance"] = "negative"
    else:
        state["stance"] = "neutral"
    state["bullets"] = []


def summarize(state):
    state["bullets"] = [
        "topic:" + state["topic"],
        "stance:" + state["stance"],
        "words:" + str(len(state["request"].split())),
    ]


def route_after_classify(state):
    return "empty" if not state["request"].strip() else "summarize"


def build():
    graph = StateGraph(dict)
    graph.add_node("classify", classify)
    graph.add_node("summarize", summarize)
    graph.add_edge(START, "classify")
    graph.add_conditional_edges(
        "classify",
        route_after_classify,
        {"empty": END, "summarize": "summarize"},
    )
    graph.add_edge("summarize", END)
    return graph.compile()


_graph = build()


def handle(payload):
    return _graph.invoke({"request": payload["request"]})
