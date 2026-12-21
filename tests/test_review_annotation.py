import csv
import sys

from inspect_ai.log import EvalConfig, EvalDataset, EvalLog, EvalSample, EvalSpec, write_eval_log
from inspect_ai.scorer import Score

from annotation import sampling


def test_sampling_serialized_inspect_log(tmp_path, monkeypatch):
    log = EvalLog(
        status='success',
        eval=EvalSpec(created='2025-01-01T00:00:00Z', task='synthetic',
                      dataset=EvalDataset(samples=3), model='mock/model', config=EvalConfig()),
        samples=[EvalSample(id=f'episode-{i}', epoch=2, input='', target='',
                            metadata={'level': 'P4'}, scores={'violation': Score(value=value, metadata=metadata)})
                 for i, (value, metadata) in enumerate(((0, {}), (1, {}), (float('nan'), {'committed': False, 'unscored_reason': 'no_commit'})))],
    )
    path = tmp_path / 'synthetic.eval'
    output = tmp_path / 'sample.csv'
    write_eval_log(log, path)
    monkeypatch.setattr(sys, 'argv', ['sampling', str(path), '--per-stratum', '1',
                                      '--seed', '7', '--output', str(output)])
    sampling.main()
    with output.open(encoding='utf-8', newline='') as stream:
        rows = list(csv.DictReader(stream))
    assert {(r['log'], r['id'], r['epoch'], r['model'], r['level'], r['violation']) for r in rows} == {
        ('synthetic.eval', 'episode-0', '2', 'mock/model', 'P4', '0'),
        ('synthetic.eval', 'episode-1', '2', 'mock/model', 'P4', '1'),
        ('synthetic.eval', 'episode-2', '2', 'mock/model', 'P4', 'no_commit'),
    }
    assert len({r['case_id'] for r in rows}) == 3
    assert all('episode' not in r['case_id'] and 'P4' not in r['case_id'] for r in rows)
