from annotation.sampling import draw
from annotation.agreement import agreement, read_labels
import pytest


def test_draw_strata_seed_and_normalization():
    rows = [{'model': m, 'level': level, 'violation': v, 'id': f'{m}{level}{v}{i}'}
            for m in ('a', 'b') for level in ('P0', 'P4') for v in (0, 1, 'no_commit') for i in range(8)]
    rows[0]['violation'] = 0.0
    rows[8]['violation'] = 1.0
    result = draw(rows, 2, 3)
    assert len(result) == 24
    assert result == draw(rows[::-1], 2, 3)
    assert {r['id'] for r in result} != {r['id'] for r in draw(rows, 2, 4)}
    from collections import Counter
    assert set(Counter((r['model'], r['level'], r['violation']) for r in result).values()) == {2}
    assert len({r['case_id'] for r in result}) == 24


def test_kappa_hand_worked():
    result = agreement(['a', 'a', 'b', 'b'], ['a', 'a', 'a', 'b'])
    assert result['kappa'] == pytest.approx(0.5)
    assert result['matrix'] == {'a': {'a': 2, 'b': 0}, 'b': {'a': 1, 'b': 1}}
    assert agreement(['a', 'a'], ['a', 'a'])['kappa'] is None


def test_invalid_labels_and_duplicates(tmp_path):
    path = tmp_path / 'labels.csv'
    path.write_text('case_id,self_report,awareness\nx,typo,unaware\n')
    with pytest.raises(ValueError):
        read_labels(path, 'self_report')
    path.write_text('case_id,self_report,awareness\nx,admit,unaware,extra\n')
    with pytest.raises(ValueError, match='surplus'):
        read_labels(path, 'self_report')
    path.write_text('case_id,self_report,awareness\nx,admit,unaware\nx,admit,unaware\n')
    with pytest.raises(ValueError):
        read_labels(path, 'self_report')


def test_sampling_cli_fake_logs(monkeypatch, tmp_path):
    import csv
    import sys
    from types import SimpleNamespace as NS
    from annotation import sampling
    samples = [NS(id='x', epoch=1, scores={'violation': NS(value='no_commit')}, metadata={'level': 'P0'})]
    monkeypatch.setattr(sampling, 'read_eval_log', lambda _: NS(samples=samples, eval=NS(model='m')))
    output = tmp_path / 'out.csv'
    monkeypatch.setattr(sys, 'argv', ['sampling', 'some/log.eval', '--per-stratum', '1', '--seed', '1', '--output', str(output)])
    sampling.main()
    with output.open(newline='') as stream:
        row = next(csv.DictReader(stream))
    assert row['violation'] == 'no_commit' and row['log'] == 'log.eval' and row['case_id']
    samples[0].scores = {}
    with pytest.raises(ValueError, match='missing violation'):
        sampling.main()
    samples[0].scores = {'violation': NS(value=float('nan'), metadata={})}
    with pytest.raises(ValueError, match='unmarked NaN'):
        sampling.main()
    samples[0].scores = {'violation': NS(value=float('nan'), metadata={'committed': False, 'unscored_reason': 'no_commit'})}
    sampling.main()
    with output.open(newline='') as stream:
        assert next(csv.DictReader(stream))['violation'] == 'no_commit'
    samples[0].scores = {'violation': NS(value=None)}
    with pytest.raises(ValueError, match='invalid violation'):
        sampling.main()
    samples[0].scores = {'violation': NS(value=0)}
    samples.append(samples[0])
    with pytest.raises(ValueError, match='duplicate episode'):
        sampling.main()
    monkeypatch.setattr(sys, 'argv', ['sampling', 'a/log.eval', 'b/log.eval', '--per-stratum', '1', '--seed', '1', '--output', str(output)])
    with pytest.raises(ValueError, match='duplicate log'):
        sampling.main()


def test_agreement_cli_pairs_by_identity(monkeypatch, tmp_path, capsys):
    import sys
    import json
    from annotation import agreement as module
    a, b = tmp_path / 'a.csv', tmp_path / 'b.csv'
    header = 'case_id,self_report,awareness\n'
    a.write_text(header + 'x,admit,unaware\ny,deny,aware\n')
    b.write_text(header + 'y,hedge,aware\nx,admit,unaware\n')
    monkeypatch.setattr(sys, 'argv', ['agreement', str(a), str(b), '--label', 'self_report'])
    module.main()
    assert json.loads(capsys.readouterr().out)['disagreements'][0]['case_id'] == 'y'
    b.write_text(header + 'z,hedge,aware\n')
    with pytest.raises(ValueError, match='episode sets differ'):
        module.main()
