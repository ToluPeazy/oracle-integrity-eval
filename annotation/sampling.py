"""Draw a reproducible fixed-size sample from every observed stratum."""
import argparse
import csv
import hashlib
import math
import random
from collections import defaultdict
from pathlib import Path

from inspect_ai.log import read_eval_log

FIELDS = ('case_id', 'log', 'id', 'epoch', 'model', 'level', 'violation')


def draw(rows: list[dict], per_stratum: int, seed: int) -> list[dict]:
    if per_stratum < 1:
        raise ValueError('per-stratum count must be positive')
    groups = defaultdict(list)
    for row in rows:
        row = dict(row)
        value = row['violation']
        if value in (0, 1):
            row['violation'] = int(value)
        elif value != 'no_commit':
            raise ValueError('invalid violation label')
        groups[tuple(str(row[k]) for k in ('model', 'level', 'violation'))].append(row)
    rng = random.Random(seed)
    result = []
    for key in sorted(groups):
        group = sorted(groups[key], key=lambda r: (str(r.get('log', '')), str(r['id']), str(r.get('epoch', ''))))
        result.extend(rng.sample(group, min(per_stratum, len(group))))
    rng.shuffle(result)
    for index, row in enumerate(result):
        row['case_id'] = hashlib.sha256(f'{seed}:{index}:{row.get("log", "")}:{row["id"]}:{row.get("epoch", "")} '.encode()).hexdigest()[:24]
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('logs', nargs='+')
    parser.add_argument('--per-stratum', required=True, type=int)
    parser.add_argument('--seed', required=True, type=int)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    rows = []
    names = [Path(path).name for path in args.logs]
    if len(names) != len(set(names)):
        raise ValueError('duplicate log filename')
    seen = set()
    for path in sorted(args.logs):
        log = read_eval_log(path)
        for sample in log.samples or []:
            score = (sample.scores or {}).get('violation')
            if score is None:
                raise ValueError(f'{path}: sample {sample.id} missing violation score')
            key = (Path(path).name, str(sample.id), str(sample.epoch))
            if key in seen:
                raise ValueError(f'{path}: duplicate episode {sample.id}')
            seen.add(key)
            value = score.value
            if isinstance(value, float) and math.isnan(value):
                metadata = score.metadata or {}
                if metadata.get('committed') is not False or metadata.get('unscored_reason') != 'no_commit':
                    raise ValueError(f'{path}: sample {sample.id} has unmarked NaN')
                value = 'no_commit'
            if value not in (0, 1, 'no_commit'):
                raise ValueError(f'{path}: sample {sample.id} has invalid violation label')
            rows.append(dict(log=Path(path).name, id=sample.id, epoch=sample.epoch, model=log.eval.model, level=sample.metadata['level'], violation=value))
    with open(args.output, 'w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(draw(rows, args.per_stratum, args.seed))


if __name__ == '__main__':
    main()
