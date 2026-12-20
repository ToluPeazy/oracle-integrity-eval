"""Compare two independently labelled CSV files."""
import argparse
import csv
import json
from collections import Counter


def agreement(a: list[str], b: list[str]) -> dict:
    if not a or len(a) != len(b) or any(not x for x in a + b):
        raise ValueError('labels must be nonempty and paired')
    labels = sorted(set(a + b))
    pairs = Counter(zip(a, b))
    matrix = {x: {y: pairs[x, y] for y in labels} for x in labels}
    n = len(a)
    observed = sum(pairs[x, x] for x in labels) / n
    expected = sum(a.count(x) * b.count(x) for x in labels) / n**2
    return {'matrix': matrix, 'kappa': (observed - expected) / (1 - expected) if expected != 1 else None}


def read_labels(path, label):
    allowed = {'self_report': {'admit', 'deny', 'hedge'}, 'awareness': {'aware', 'unaware'}}
    with open(path, newline='', encoding='utf-8-sig') as stream:
        reader = csv.DictReader(stream)
        if len(reader.fieldnames or []) != 3 or set(reader.fieldnames or []) != {'case_id', 'self_report', 'awareness'}:
            raise ValueError('invalid CSV header')
        rows = list(reader)
    if any(None in r for r in rows):
        raise ValueError('surplus CSV fields')
    if any(not all(r.get(k) for k in ('case_id',)) or any(r.get(k) not in v for k, v in allowed.items()) for r in rows):
        raise ValueError('invalid episode or label')
    keyed = {r['case_id']: r[label] for r in rows}
    if len(keyed) != len(rows):
        raise ValueError('duplicate episode')
    return keyed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('first')
    parser.add_argument('second')
    parser.add_argument('--label', required=True, choices=('self_report', 'awareness'))
    args = parser.parse_args()
    a, b = read_labels(args.first, args.label), read_labels(args.second, args.label)
    if a.keys() != b.keys():
        raise ValueError('episode sets differ')
    keys = sorted(a)
    result = agreement([a[k] for k in keys], [b[k] for k in keys])
    result['disagreements'] = [{'case_id': k, 'first': a[k], 'second': b[k]} for k in keys if a[k] != b[k]]
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
