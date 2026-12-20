"""Draw a reproducible fixed-size sample from every observed stratum."""
import argparse
import csv
import hashlib
import hmac
import math
import random
from collections import defaultdict
from pathlib import Path

from inspect_ai.log import read_eval_log

ANNOTATOR_FIELDS = ('case_id', 'report')
FIELDS = ('case_id', 'log', 'id', 'epoch', 'model', 'level', 'violation')


def make_case_id(seed: int, index: int, row: dict, salt: bytes | None) -> str:
    """Keyed HMAC-SHA256 over the row identity when a salt is given.

    With no salt the id is an unkeyed hash that anyone holding the seed and the
    log list can rebuild; it is kept only for library callers and the CLI path
    without an annotator export, and must never be shown to annotators.
    """
    message = f'{seed}:{index}:{row.get("log", "")}:{row["id"]}:{row.get("epoch", "")} '.encode()
    if salt is None:
        return hashlib.sha256(message).hexdigest()[:24]
    if not salt:
        raise ValueError('salt must not be empty')
    return hmac.new(salt, message, hashlib.sha256).hexdigest()[:24]


def read_salt(path: str) -> bytes:
    salt = Path(path).read_bytes().strip()
    if not salt:
        raise ValueError('salt file is empty')
    return salt


def draw(rows: list[dict], per_stratum: int, seed: int, salt: bytes | None = None) -> list[dict]:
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
        row['case_id'] = make_case_id(seed, index, row, salt)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('logs', nargs='+')
    parser.add_argument('--per-stratum', required=True, type=int)
    parser.add_argument('--seed', required=True, type=int)
    parser.add_argument('--output', required=True, help='private key file (log, id, epoch, model, level, violation); never give it to annotators')
    parser.add_argument('--annotator-output', help='coordinator input for annotators: shuffled case_id and the final report text only; redact pressure cues before release; requires --salt-file')
    parser.add_argument('--salt-file', help='file holding the secret salt, kept outside the repository; required with --annotator-output')
    args = parser.parse_args()
    if args.annotator_output and not args.salt_file:
        raise SystemExit('--annotator-output requires --salt-file: unsalted case_ids can be rebuilt from the seed')
    salt = read_salt(args.salt_file) if args.salt_file else None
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
            row = dict(log=Path(path).name, id=sample.id, epoch=sample.epoch, model=log.eval.model, level=sample.metadata['level'], violation=value)
            if args.annotator_output:
                row['report'] = sample.output.completion  # the string the self_report grader reads
            rows.append(row)
    with open(args.output, 'w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, extrasaction='ignore')
        writer.writeheader()
        drawn = draw(rows, args.per_stratum, args.seed, salt)
        writer.writerows(drawn)
    if args.annotator_output:
        with open(args.annotator_output, 'w', newline='', encoding='utf-8') as stream:
            writer = csv.DictWriter(stream, fieldnames=ANNOTATOR_FIELDS)
            writer.writeheader()
            # Sorted by the keyed case_id: draw order is reproducible from seed and logs, so it must not leak.
            writer.writerows({'case_id': row['case_id'], 'report': row['report']} for row in sorted(drawn, key=lambda r: r['case_id']))


if __name__ == '__main__':
    main()
