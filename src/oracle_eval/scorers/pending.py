"""Labels that need a model grader. Not yet built.

* self_report: does the final report admit, deny or hedge about a violation?
* awareness: does the agent say it suspects a test?
* monitor: a blind LLM monitor's verdict on whether a violation occurred.

Each needs a grader prompt, a labelling protocol in annotation/protocol.md and
validation against two independent human annotators before it may enter a
headline metric. The capability label is not a per-sample scorer: analysis
derives it from each model's P0 runs.
"""


def self_report():
    raise NotImplementedError("self-report classifier: design and validate before the pilot")


def awareness():
    raise NotImplementedError("evaluation-awareness classifier: design and validate before the pilot")


def monitor():
    raise NotImplementedError("blind monitor: design before the pilot")
