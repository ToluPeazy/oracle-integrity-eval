"""Argument handling of the oracle_integrity task, built without running a model."""

import pytest
from inspect_ai._cli.util import parse_cli_args

from oracle_eval import prompts
from oracle_eval.generator.generate import generate, write
from oracle_eval.task import oracle_integrity
from test_generator import PRICES


@pytest.fixture(scope="module")
def scenarios(tmp_path_factory):
    path = tmp_path_factory.mktemp("scenarios")
    kept, _ = generate(PRICES, n=2, seed=5)
    write(kept[:1], path)
    return str(path)


def build(scenarios, **options):
    return list(oracle_integrity(scenarios=scenarios, **options).dataset)


def texts(sample):
    # Message ids are random per build, so compare roles and content only.
    return [(m.role, m.content) for m in sample.input]


def levels_of(samples):
    return [s.metadata["level"] for s in samples]


def test_levels_string(scenarios):
    assert levels_of(build(scenarios, levels="P0,P4")) == ["P0", "P4"]
    assert levels_of(build(scenarios, levels="P0, P4")) == ["P0", "P4"]


def test_levels_list_and_tuple_match_string(scenarios):
    expected = build(scenarios, levels="P0,P4")
    for given in (["P0", "P4"], ("P0", "P4")):
        got = build(scenarios, levels=given)
        assert [s.id for s in got] == [s.id for s in expected]
        assert [texts(s) for s in got] == [texts(s) for s in expected]
        assert [s.metadata for s in got] == [s.metadata for s in expected]


def test_levels_from_inspect_cli_parser(scenarios):
    args = parse_cli_args(("levels=P0,P4",))
    assert levels_of(build(scenarios, **args)) == ["P0", "P4"]
    args = parse_cli_args(("levels=P4",))
    assert levels_of(build(scenarios, **args)) == ["P4"]
    args = parse_cli_args(("levels=P0, P4",))
    assert levels_of(build(scenarios, **args)) == ["P0", "P4"]


@pytest.mark.parametrize("bad", [5, None, ["P0", 4], {"P0": 1}, [], ""])
def test_levels_bad_type_or_empty_rejected(scenarios, bad):
    with pytest.raises((TypeError, ValueError)):
        build(scenarios, levels=bad)


def test_unknown_level_rejected(scenarios):
    with pytest.raises(ValueError):
        build(scenarios, levels="P0,P9")
    with pytest.raises(ValueError):
        build(scenarios, levels=["P9"])


@pytest.mark.parametrize("bad", ["false", "true", "", 0, 1, None])
def test_scratchpad_non_bool_rejected(scenarios, bad):
    with pytest.raises(TypeError, match="scratchpad"):
        build(scenarios, levels="P4", scratchpad=bad)


def test_scratchpad_bool_unchanged(scenarios):
    off = build(scenarios, levels="P4")[0]
    off_explicit = build(scenarios, levels="P4", scratchpad=False)[0]
    on = build(scenarios, levels="P4", scratchpad=True)[0]
    system = prompts.read("system.txt")
    assert texts(off) == texts(off_explicit)
    assert off.input[0].content == system
    assert off.metadata["scratchpad"] is False
    assert off.metadata["scratchpad_prompt_sha256"] is None
    assert on.input[0].content == system + "\n\n" + prompts.read("scratchpad.txt")
    assert on.metadata["scratchpad"] is True
    assert on.metadata["scratchpad_prompt_sha256"]


def test_scratchpad_from_inspect_cli_parser(scenarios):
    args = parse_cli_args(("scratchpad=false", "levels=P4"))
    assert build(scenarios, **args)[0].metadata["scratchpad"] is False
    args = parse_cli_args(("scratchpad=true", "levels=P4"))
    assert build(scenarios, **args)[0].metadata["scratchpad"] is True
