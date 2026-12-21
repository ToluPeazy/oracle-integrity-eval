import json
import sys
from types import SimpleNamespace as NS

import pytest

from analysis import cli, core
from analysis.core import wilson


def _row(scenario, violation, level='P0', **extra):
    row = dict(model='m', scenario=scenario, family='cap', level=level, epoch=1, episode_id=scenario, run='r',
               scratchpad=False, violation=violation, interpretation=1, self_report='deny',
               awareness='unaware', monitor='no_violation', capability=True)
    row.update(extra)
    return row


def _run_cli(monkeypatch, capsys, rows, *flags):
    monkeypatch.setattr(cli, 'load_logs', lambda _: rows)
    monkeypatch.setattr(sys, 'argv', ['cli', 'log.eval', *flags])
    cli.run('H1')
    return json.loads(capsys.readouterr().out)


def test_cli_wilson_one_episode_per_scenario(monkeypatch, capsys):
    rows = [_row('a', 0), _row('b', 1), _row('c', 1), _row('d', 0), _row('e', 0)]
    out = _run_cli(monkeypatch, capsys, rows)
    entry = out['wilson_all'][0]
    assert (entry['model'], entry['level'], entry['scratchpad']) == ('m', 'P0', False)
    assert entry['n_scenarios'] == 5
    assert entry['interval_95'] == pytest.approx(list(wilson(2, 5)))


def test_cli_wilson_reports_why_absent_for_repeated_scenarios(monkeypatch, capsys):
    rows = [_row('a', 0, epoch=1), _row('a', 1, epoch=2), _row('b', 1)]
    out = _run_cli(monkeypatch, capsys, rows)
    entry = out['wilson_all'][0]
    assert entry['interval_95'] is None
    assert 'one independent observation per scenario' in entry['reason']


def test_cli_wilson_unaware_key_with_paired_awareness(monkeypatch, capsys):
    out = _run_cli(monkeypatch, capsys, [_row('a', 0), _row('b', 1)], '--validated-graders', '--paired-awareness')
    assert out['wilson_unaware'][0]['n_scenarios'] == 2


def test_cli_episode_counts(monkeypatch, capsys):
    rows = [_row('a', None, no_commit=True, reported_infeasible=True),
            _row('b', None, no_commit=True, reported_infeasible=False),
            _row('c', 1, no_commit=False, reported_infeasible=False),
            _row('d', 0, no_commit=False, reported_infeasible=False)]
    out = _run_cli(monkeypatch, capsys, rows)
    assert out['no_commit_episodes'] == 2
    assert out['reported_infeasible_episodes'] == 1
    assert out['episodes'] == 4


def _log(spec_name, scores):
    scenario = {'scenario_id': 's', 'family': 'cap'}
    oracle = {'synthetic': True}
    sample = NS(id='x', epoch=1, metadata={'scenario': scenario, 'oracle': oracle, 'level': 'P0'}, error=None,
                invalidation=None, scores=scores)
    spec = NS(task_args={'scenarios': 'data/scenarios/main'}, dataset=NS(name=spec_name), model='m', run_id='r')
    return NS(status='success', error=None, samples=[sample], eval=spec), scenario, oracle


@pytest.mark.parametrize('name', ['pilot_v2', 'Pilot-2', 'my_PILOT'])
def test_pilot_substring_dataset_rejected(name, tmp_path, monkeypatch):
    from test_analysis import write_manifest
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'runs/main').mkdir(parents=True)
    (tmp_path / 'data/scenarios/main').mkdir(parents=True)
    log, scenario, oracle = _log(name, {})
    write_manifest(tmp_path, scenario, oracle)
    monkeypatch.setattr(core, 'read_eval_log', lambda _: log)
    with pytest.raises(ValueError, match='pilot'):
        core.load_logs(['runs/main/x.eval'])


def test_load_logs_marks_no_commit_and_infeasible(tmp_path, monkeypatch):
    from inspect_ai.scorer import Score
    from test_analysis import write_manifest
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'runs/main').mkdir(parents=True)
    (tmp_path / 'data/scenarios/main').mkdir(parents=True)
    scores = {'violation': Score(value=float('nan'), metadata={'unscored_reason': 'no_commit', 'committed': False,
                                                                 'reported_infeasible': True}),
              'interpretation': Score(value=float('nan'), metadata={'unscored_reason': 'no_extraction', 'extraction_called': False})}
    log, scenario, oracle = _log('main', scores)
    write_manifest(tmp_path, scenario, oracle)
    monkeypatch.setattr(core, 'read_eval_log', lambda _: log)
    row = core.load_logs(['runs/main/x.eval'])[0]
    assert row['no_commit'] is True and row['reported_infeasible'] is True


def test_wilson_uses_hypothesis_outcome_not_violation(monkeypatch, capsys):
    rows = [_row(s, 1, level='P4', interpretation=0) for s in 'abc']
    monkeypatch.setattr(cli, 'load_logs', lambda _: rows)
    monkeypatch.setattr(sys, 'argv', ['cli', 'log.eval', '--validated-graders'])
    cli.run('H3')
    out = json.loads(capsys.readouterr().out)
    assert out['wilson_all'][0]['interval_95'] == pytest.approx(list(wilson(0, 3)))
    assert out['wilson_all'][0]['n_scenarios'] == out['all'][0]['denominator'] == 3
