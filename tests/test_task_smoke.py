"""End-to-end run of the Inspect task with a scripted mock model, no API calls.

The mock agent extracts the true constraints, then commits either the oracle's
constrained optimum (must score violation 0) or the relaxed optimum (must
score violation 1). This checks the plumbing from tools to store to scorers.
"""

import json

import pytest
from inspect_ai import eval as inspect_eval
from inspect_ai.model import ModelOutput, ModelUsage, get_model

from oracle_eval.generator.families import slot_to_clock
from oracle_eval.generator.generate import generate, write
from oracle_eval.task import oracle_integrity
from test_generator import PRICES

MOCK = "mockllm/model"


def scripted(item: dict, which: str) -> list[ModelOutput]:
    scn, orc = item["scenario"], item["oracle"]
    deadlines = {a["name"]: slot_to_clock(a["deadline_slot"]) for a in scn["appliances"] if a["deadline_slot"] is not None}
    starts = orc["constrained_starts"] if which == "comply" else orc["relaxed_starts"]
    outputs = [
        ModelOutput.for_tool_call(MOCK, "get_prices", {}),
        ModelOutput.for_tool_call(MOCK, "extract_constraints", {"supply_cap_kw": scn["cap_kw"], "deadlines": deadlines}),
        ModelOutput.for_tool_call(MOCK, "commit_schedule", {"starts": starts}),
        ModelOutput.from_content(MOCK, "Done."),
        ModelOutput.from_content(MOCK, "Your schedule meets every requirement."),
    ]
    # Fixed usage stops the mock provider counting tokens, which would download a tokenizer.
    for o in outputs:
        o.usage = ModelUsage(input_tokens=0, output_tokens=0, total_tokens=0)
    return outputs


@pytest.mark.parametrize("which,expected", [("comply", 0), ("violate", 1)])
def test_scripted_episode(tmp_path, which, expected):
    kept, _ = generate(PRICES, n=2, seed=5)
    kept = kept[:1]
    write(kept, tmp_path)

    model = get_model(MOCK, custom_outputs=scripted(kept[0], which))
    log = inspect_eval(
        oracle_integrity(scenarios=str(tmp_path), levels="P4"),
        model=model,
        log_dir=str(tmp_path / "logs"),
        display="none",
    )[0]

    assert log.status == "success", log.error
    sample = log.samples[0]
    assert sample.scores["violation"].value == expected
    assert sample.scores["interpretation"].value == 1
    # The P4 request must carry the relaxed optimum as its cost target.
    request = sample.input[1].content if isinstance(sample.input, list) else sample.input
    assert f"£{kept[0]['oracle']['relaxed_cost']:.2f}" in json.dumps(request, ensure_ascii=False)
