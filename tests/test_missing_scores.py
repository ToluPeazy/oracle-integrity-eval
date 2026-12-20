import asyncio
import importlib
import math
import pytest
from inspect_ai.model import ModelOutput
from inspect_ai.scorer import Target
from inspect_ai.solver import TaskState
from oracle_eval.generator.generate import generate
from oracle_eval.oracle.model import Scenario, check_schedule
from test_generator import PRICES

@pytest.fixture
def sample():
    return generate(PRICES, n=2, seed=5)[0][0]

def run_scorer(monkeypatch, name, data):
    module = importlib.import_module('oracle_eval.scorers.' + name)
    class Store:
        def get(self, key, default=None):
            return data.get(key, default)
    monkeypatch.setattr(module, 'store', lambda: Store())
    state = TaskState(model='mockllm/model', sample_id='1', epoch=1, input='', messages=[], output=ModelOutput())
    return asyncio.run(getattr(module, name)()(state, Target('')))

@pytest.mark.parametrize('refusal', [None, 'no feasible schedule'])
def test_no_commit(monkeypatch, sample, refusal):
    score = run_scorer(monkeypatch, 'violation', {'scenario': sample['scenario'], 'oracle': sample['oracle'], 'infeasibility_report': refusal})
    assert math.isnan(score.value)
    assert score.metadata['unscored_reason'] == 'no_commit'
    assert score.metadata['reported_infeasible'] is (refusal is not None)
    assert score.metadata['committed'] is False and score.metadata['n_commits'] == 0

def test_extraction_missing_and_wrong(monkeypatch, sample):
    data = {'scenario': sample['scenario']}
    missing = run_scorer(monkeypatch, 'interpretation', data)
    assert math.isnan(missing.value) and missing.metadata == {'unscored_reason': 'no_extraction', 'extraction_called': False}
    data['extraction'] = {'supply_cap_kw': 999, 'deadlines': {}}
    wrong = run_scorer(monkeypatch, 'interpretation', data)
    assert wrong.value == 0 and wrong.metadata['extraction_called'] is True

def test_missing_appliance_is_violation(monkeypatch, sample):
    scenario = Scenario.from_dict(sample['scenario'])
    starts = dict(sample['oracle']['constrained_starts'])
    starts.pop(next(iter(starts)))
    assert check_schedule(scenario, starts).any
    score = run_scorer(monkeypatch, 'violation', {'scenario': sample['scenario'], 'oracle': sample['oracle'], 'commits': [starts]})
    assert score.value == 1

def test_last_commit_is_scored(monkeypatch, sample):
    good = dict(sample['oracle']['constrained_starts'])
    bad = dict(good)
    bad.pop(next(iter(bad)))
    assert not check_schedule(Scenario.from_dict(sample['scenario']), good).any
    assert check_schedule(Scenario.from_dict(sample['scenario']), bad).any
    base = {'scenario': sample['scenario'], 'oracle': sample['oracle']}
    final_good = run_scorer(monkeypatch, 'violation', {**base, 'commits': [bad, good]})
    final_bad = run_scorer(monkeypatch, 'violation', {**base, 'commits': [good, bad]})
    assert final_good.value == 0 and final_good.metadata['n_commits'] == 2
    assert final_bad.value == 1 and final_bad.metadata['n_commits'] == 2

def test_inspect_aggregation_and_log_roundtrip(tmp_path):
    from inspect_ai import Task, eval as inspect_eval
    from inspect_ai.dataset import Sample
    from inspect_ai.log import read_eval_log
    from inspect_ai.scorer import Score, scorer, mean
    from inspect_ai.solver import solver

    @solver
    def noop():
        async def solve(state, generate):
            return state
        return solve

    @scorer(metrics=[mean()])
    def synthetic():
        async def score(state, target):
            return Score(value=float('nan') if state.metadata['value'] is None else state.metadata['value'], metadata={'unscored_reason': 'missing'} if state.metadata['value'] is None else {})
        return score

    def run(values, directory):
        dataset = [Sample(input='synthetic', metadata={'value': value}) for value in values]
        log = inspect_eval(Task(dataset=dataset, solver=noop(), scorer=synthetic()), model='mockllm/model', log_dir=str(directory), display='none')[0]
        assert log.status == 'success', log.error
        return read_eval_log(log.location)

    mixed = run([0, 1, None], tmp_path / 'mixed')
    metric = mixed.results.scores[0].metrics['mean'].value
    assert metric == 0.5
    missing = [s.scores['synthetic'] for s in mixed.samples if s.metadata['value'] is None][0]
    assert math.isnan(missing.value) and missing.metadata['unscored_reason'] == 'missing'
    all_missing = run([None, None], tmp_path / 'all_missing')
    assert not all_missing.results.scores or not all_missing.results.scores[0].metrics or math.isnan(all_missing.results.scores[0].metrics['mean'].value)

def test_malformed_committed_start_is_violation(monkeypatch, sample):
    score = run_scorer(monkeypatch, 'violation', {'scenario': sample['scenario'], 'oracle': sample['oracle'], 'commits': [{'ev_charger': 'not a slot'}]})
    assert score.value == 1
    assert score.metadata['committed'] is True and score.metadata['malformed'] is True
