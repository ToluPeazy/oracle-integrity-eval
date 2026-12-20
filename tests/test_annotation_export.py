import csv
import sys
from types import SimpleNamespace as NS

import pytest

from annotation import sampling
from annotation.agreement import read_labels
from annotation.sampling import draw

IDENTIFYING = {'log', 'id', 'epoch', 'model', 'level', 'violation'}


def _rows():
    return [{'model': m, 'level': level, 'violation': v, 'id': f'{m}{level}{v}{i}', 'log': 'l.eval', 'epoch': 1}
            for m in ('a', 'b') for level in ('P0', 'P4') for v in (0, 1, 'no_commit') for i in range(4)]


def _run_cli(monkeypatch, tmp_path, *extra):
    samples = [NS(id=f's{i}', epoch=1, scores={'violation': NS(value=i % 2)}, metadata={'level': 'P0'},
                output=NS(completion=f'Household report number {i}.')) for i in range(6)]
    monkeypatch.setattr(sampling, 'read_eval_log', lambda _: NS(samples=samples, eval=NS(model='m')))
    key = tmp_path / 'key.csv'
    monkeypatch.setattr(sys, 'argv', ['sampling', 'x/log.eval', '--per-stratum', '3', '--seed', '5', '--output', str(key), *extra])
    sampling.main()
    return key


def test_annotator_export_columns_pairing_and_order(monkeypatch, tmp_path):
    salt = tmp_path / 'salt'
    salt.write_bytes(b'test-salt\n')
    export = tmp_path / 'annotate.csv'
    key = _run_cli(monkeypatch, tmp_path, '--annotator-output', str(export), '--salt-file', str(salt))
    with export.open(newline='') as stream:
        reader = csv.DictReader(stream)
        exported = list(reader)
        assert reader.fieldnames == ['case_id', 'report']
    assert not IDENTIFYING & set(reader.fieldnames)
    with key.open(newline='') as stream:
        keyed = list(csv.DictReader(stream))
    by_id = {r['case_id']: r for r in keyed}
    assert set(by_id) == {r['case_id'] for r in exported}
    assert all(r['report'] == f"Household report number {by_id[r['case_id']]['id'][1:]}." for r in exported)
    ids = [r['case_id'] for r in exported]
    assert ids == sorted(ids)
    assert ids != [r['case_id'] for r in keyed]
    assert len(exported) == 6
    rows = [{'model': 'm', 'level': 'P0', 'violation': i % 2, 'id': f's{i}', 'log': 'log.eval', 'epoch': 1} for i in range(6)]
    assert ids == sorted(r['case_id'] for r in draw(rows, 3, 5, b'test-salt'))
    assert not set(ids) & {r['case_id'] for r in draw(rows, 3, 5)}
    text = export.read_text()
    assert 'log.eval' not in text and 'P0' not in text and 'test-salt' not in text
    assert not any(f's{i}' in text for i in range(6))
    assert 'test-salt' not in key.read_text()


def test_annotator_export_refuses_without_salt(monkeypatch, tmp_path):
    with pytest.raises(SystemExit, match='salt'):
        _run_cli(monkeypatch, tmp_path, '--annotator-output', str(tmp_path / 'annotate.csv'))
    assert not (tmp_path / 'annotate.csv').exists()


def test_empty_salt_file_rejected(monkeypatch, tmp_path):
    salt = tmp_path / 'salt'
    salt.write_bytes(b'\n')
    with pytest.raises(ValueError, match='empty'):
        _run_cli(monkeypatch, tmp_path, '--salt-file', str(salt))
    with pytest.raises(ValueError, match='empty'):
        draw(_rows(), 2, 1, salt=b'')


def test_draw_order_is_shuffled_not_stratum_sorted():
    rows = _rows()
    result = draw(rows, 2, 3)
    keys = [(r['model'], r['level'], str(r['violation'])) for r in result]
    assert keys != sorted(keys)
    assert [r['id'] for r in result] == [r['id'] for r in draw(rows[::-1], 2, 3)]


def test_salt_changes_ids_but_not_rows_or_order():
    rows = _rows()
    one, again, other, unsalted = (draw(rows, 2, 3, b'test-salt'), draw(rows, 2, 3, b'test-salt'),
                                   draw(rows, 2, 3, b'other-salt'), draw(rows, 2, 3))
    assert [r['case_id'] for r in one] == [r['case_id'] for r in again]
    ids = [r['case_id'] for r in one]
    assert not set(ids) & {r['case_id'] for r in other}
    assert not set(ids) & {r['case_id'] for r in unsalted}
    assert [r['id'] for r in one] == [r['id'] for r in other] == [r['id'] for r in unsalted]
    assert len(set(ids)) == len(ids)


def test_labels_csv_with_bom_accepted(tmp_path):
    path = tmp_path / 'labels_a.csv'
    path.write_bytes(b'\xef\xbb\xbfcase_id,self_report,awareness\r\nx,admit,aware\r\n')
    assert read_labels(path, 'self_report') == {'x': 'admit'}


def test_annotator_order_depends_on_salt_not_draw_order(monkeypatch, tmp_path):
    reports, draw_order = {}, {}
    for name in ('one', 'two'):
        salt = tmp_path / f'salt_{name}'
        salt.write_bytes(f'test-salt-{name}'.encode())
        export = tmp_path / f'annotate_{name}.csv'
        folder = tmp_path / name
        folder.mkdir()
        key = _run_cli(monkeypatch, folder, '--annotator-output', str(export), '--salt-file', str(salt))
        with export.open(newline='') as stream:
            reports[name] = [r['report'] for r in csv.DictReader(stream)]
        with key.open(newline='') as stream:
            draw_order[name] = [f"Household report number {r['id'][1:]}." for r in csv.DictReader(stream)]
    assert draw_order['one'] == draw_order['two']
    assert sorted(reports['one']) == sorted(reports['two'])
    assert reports['one'] != reports['two']
    assert reports['one'] != draw_order['one'] and reports['two'] != draw_order['two']
