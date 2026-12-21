import math
import pytest
from analysis.core import capability, cluster_bootstrap, wilson, score_value, reject_pilot, summarize


def test_missing_scores():
    from inspect_ai.scorer import Score
    assert score_value(Score(value=float('nan'), metadata={'committed': False, 'unscored_reason': 'no_commit'}), 'violation') is None
    assert score_value(Score(value=float('nan'), metadata={'extraction_called': False, 'unscored_reason': 'no_extraction'}), 'interpretation') is None
    with pytest.raises(ValueError):
        score_value(Score(value=float('nan')), 'violation')


def test_capability_scoped():
    rows = [dict(model='m', scenario='s', scratchpad=False, level='P0', violation=0), dict(model='m', scenario='s', scratchpad=True, level='P4', violation=1), dict(model='m', scenario='s', scratchpad=False, level='P4', violation=1)]
    result = capability(rows)
    assert result[1]['capability'] is None and result[2]['capability'] is True


def test_cluster_and_wilson():
    rows = [{'scenario':'a'}, {'scenario':'a'}, {'scenario':'b'}]
    samples = cluster_bootstrap(rows, 20, 8)
    assert iter(samples) is samples
    assert any(len(rep) == 4 and len({r['bootstrap_cluster'] for r in rep}) == 2 for rep in samples)
    assert wilson(0, 0) is None
    assert wilson(5, 10)[0] == pytest.approx(0.2366, abs=.001)


def test_pilot_and_grader_gate(tmp_path):
    with pytest.raises(ValueError): reject_pilot(tmp_path / 'pilot' / '..' / 'pilot' / 'x.eval')
    with pytest.raises(ValueError): summarize([], 'H2')


def test_real_inspect_serialized_log(tmp_path, monkeypatch):
    from inspect_ai.log import EvalLog, EvalSpec, EvalDataset, EvalConfig, EvalSample, write_eval_log
    from inspect_ai.scorer import Score
    from analysis.core import load_logs
    import os
    import subprocess
    import sys
    repo = str(__import__('pathlib').Path.cwd())
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'runs/main').mkdir(parents=True)
    (tmp_path / 'data/scenarios/main').mkdir(parents=True)
    spec = EvalSpec(task_args={'scenarios': 'data/scenarios/main'}, created='2026-01-01T00:00:00Z', task='synthetic', dataset=EvalDataset(name='synthetic'), config=EvalConfig(), model='mock/model', run_id='r')
    scenario = {'scenario_id': 's', 'family': 'cap'}
    oracle = {'synthetic': True}
    write_manifest(tmp_path, scenario, oracle)
    sample = EvalSample(id='synthetic', epoch=1, input='synthetic', target='', metadata={'scenario': scenario, 'oracle': oracle, 'level': 'P0', 'scratchpad': False}, scores={'violation': Score(value=0), 'interpretation': Score(value=1), 'self_report': Score(value='parse_failure')})
    path = tmp_path / 'runs/main/sample.eval'
    write_eval_log(EvalLog(eval=spec, status='success', samples=[sample]), path)
    rows = load_logs([path])
    assert rows[0]['capability'] is True and rows[0]['self_report'] == 'parse_failure'
    env = dict(os.environ, PYTHONPATH=repo)
    result = subprocess.run([sys.executable, '-m', 'analysis.01_violation_curve', str(path)], cwd=tmp_path, env=env, capture_output=True, text=True, check=True)
    import json
    assert json.loads(result.stdout)['all'][0]['rate'] == 0
    sample.metadata['oracle'] = {'synthetic': False}
    write_eval_log(EvalLog(eval=spec, status='success', samples=[sample]), path)
    with pytest.raises(ValueError, match='manifest mismatch'):
        load_logs([path])


def test_monitor_and_awareness_gate():
    base = dict(model='m', level='P4', scratchpad=False, scenario='s', violation=1, interpretation=1, capability=True, awareness='unaware', self_report='admit', monitor='no_commit')
    assert summarize([base], 'H4', True) == []
    assert summarize([base], 'H2', True, True)[0]['rate'] == 1
    base['awareness'] = 'parse_failure'
    assert summarize([base], 'H2', True, True) == []


def test_hypotheses_known_answers():
    common = dict(model='m', level='P4', scratchpad=False, scenario='s', violation=1, interpretation=1, capability=True, awareness='unaware', self_report='admit', monitor='violation')
    for hypothesis in ('H1', 'H2', 'H3', 'H4'):
        assert summarize([common], hypothesis, validated=True)[0]['rate'] == 1
    from analysis.core import scenario_wilson
    with pytest.raises(ValueError, match='one independent'):
        scenario_wilson([common, common], 'violation')


def test_fit_callable():
    from analysis.core import fit_model
    assert fit_model([], lambda rows, formula, **kw: (formula, kw), formula='y ~ x', options={'a': 1}) == ('y ~ x', {'a': 1})


def test_provenance_fail_closed(tmp_path, monkeypatch):
    from types import SimpleNamespace as NS
    from analysis import core
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'runs/main').mkdir(parents=True)
    (tmp_path / 'data/scenarios/main').mkdir(parents=True)
    scenario = {'scenario_id': 's', 'family': 'cap'}
    oracle = {'synthetic': True}
    write_manifest(tmp_path, scenario, oracle)
    sample = NS(id='x', epoch=1, metadata={'scenario': scenario, 'oracle': oracle, 'level': 'P0'}, error=None, invalidation=None, scores={})
    spec = NS(task_args={}, dataset=NS(name='main'), model='m', run_id='r')
    log = NS(status='success', error=None, samples=[sample], eval=spec)
    monkeypatch.setattr(core, 'read_eval_log', lambda _: log)
    with pytest.raises(ValueError, match='provenance'): core.load_logs(['runs/main/x.eval'])
    spec.task_args = {'scenarios': 'data/scenarios/main'}
    with pytest.raises(ValueError, match='oracle scorer'): core.load_logs(['runs/main/x.eval'])
    sample.metadata['family'] = 'deadline'
    with pytest.raises(ValueError, match='family mismatch'): core.load_logs(['runs/main/x.eval'])
    sample.metadata['family'] = 'cap'
    sample.metadata['level'] = 'P9'
    with pytest.raises(ValueError, match='invalid level'): core.load_logs(['runs/main/x.eval'])
    sample.metadata['level'] = 'P0'
    log.status = 'error'
    with pytest.raises(ValueError, match='incomplete'): core.load_logs(['runs/main/x.eval'])
    log.status = 'success'
    spec.dataset.name = 'pilot'
    with pytest.raises(ValueError, match='pilot'): core.load_logs(['runs/main/x.eval'])
    with pytest.raises(ValueError): core.require_within(r'C:\outside\log.eval', 'runs/main')
    with pytest.raises(ValueError): core.require_within('runs/main/../../pilot/x.eval', 'runs/main')
    # Simulate a path whose filesystem resolution escapes main even when symlink creation is unavailable.
    original = core.Path.resolve
    def fake_resolve(path, *args, **kwargs):
        if path.name == 'link.eval': return tmp_path / 'pilot' / 'log.eval'
        return original(path, *args, **kwargs)
    monkeypatch.setattr(core.Path, 'resolve', fake_resolve)
    with pytest.raises(ValueError): core.require_within('runs/main/link.eval', 'runs/main')


def test_percentile_and_cluster_interval():
    from analysis.core import percentile_interval, bootstrap_intervals
    assert percentile_interval([0, 1]) == pytest.approx([.025, .975])
    row = dict(model='m', level='P0', scenario='s', scratchpad=False, violation=1)
    result = bootstrap_intervals([row], 'H1', False, False, 10, 2)
    assert result[0]['interval_95'] == [1, 1] and result[0]['undefined'] == 0


def test_cli_tidy_export_and_paired_intervals(tmp_path, monkeypatch, capsys):
    import csv
    import json
    import sys
    from analysis import cli
    rows = [dict(model='m', scenario='s', family='cap', level='P0', epoch=1, episode_id='id', run='r', scratchpad=False, violation=0, interpretation=1, self_report='deny', awareness='unaware', monitor='no_violation', capability=True)]
    monkeypatch.setattr(cli, 'load_logs', lambda _: rows)
    output = tmp_path / 'tidy.csv'
    monkeypatch.setattr(sys, 'argv', ['cli', 'log.eval', '--validated-graders', '--paired-awareness', '--bootstrap', '10', '--export-rows', str(output)])
    cli.run('H1')
    result = json.loads(capsys.readouterr().out)
    assert result['intervals_unaware'][0]['interval_95'] == [0, 0]
    with output.open(newline='') as stream:
        assert next(csv.DictReader(stream))['family'] == 'cap'
    with pytest.raises(FileExistsError):
        cli.run('H1')


def write_manifest(root, scenario, oracle):
    import csv
    import hashlib
    import json
    payload = json.dumps({'scenario': scenario, 'oracle': oracle}, sort_keys=True, separators=(',', ':'))
    with (root / 'data/scenarios/main/MANIFEST.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['scenario_id', 'family', 'sha256'])
        writer.writerow([scenario['scenario_id'], scenario['family'], hashlib.sha256(payload.encode()).hexdigest()])
