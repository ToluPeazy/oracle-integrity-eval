"""Episode extraction and descriptive, scenario-aware analysis primitives."""
from __future__ import annotations
import math
import os
import csv
import hashlib
import json
import random
from collections import defaultdict
from pathlib import Path, PureWindowsPath
from inspect_ai.log import read_eval_log


def reject_pilot(path):
    p = Path(path)
    if any(x.casefold() == 'pilot' for x in p.parts) or any(x.casefold() == 'pilot' for x in PureWindowsPath(str(path)).parts) or any(x.casefold() == 'pilot' for x in p.resolve().parts):
        raise ValueError(f'pilot path rejected: {path}')


def require_within(path, root):
    p = Path(path)
    # Foreign Windows absolute paths must not be interpreted as local relative paths.
    if PureWindowsPath(str(path)).is_absolute() and not p.is_absolute():
        raise ValueError('foreign absolute path rejected')
    lexical = Path(os.path.abspath(p))
    target = Path(os.path.abspath(root))
    if not lexical.is_relative_to(target) or not p.resolve().is_relative_to(target.resolve()):
        raise ValueError(f'path outside required root: {path}')
    reject_pilot(path)


def score_value(score, name):
    if score is None:
        return None
    value = score.value
    if isinstance(value, float) and math.isnan(value):
        metadata = score.metadata or {}
        expected = {'violation': ('no_commit', 'committed'), 'interpretation': ('no_extraction', 'extraction_called')}
        if name not in expected or metadata.get('unscored_reason') != expected[name][0] or metadata.get(expected[name][1]) is not False:
            raise ValueError(f'unmarked NaN for {name}')
        return None
    return value


def load_logs(paths):
    rows = []
    identities = set()
    for path in paths:
        require_within(path, Path('runs/main'))
        log = read_eval_log(str(path))
        if log.status != 'success' or log.error or log.samples is None:
            raise ValueError('failed or incomplete run')
        if 'pilot' in (log.eval.dataset.name or '').casefold():
            raise ValueError('pilot dataset rejected')
        args = log.eval.task_args or {}
        if not args.get('scenarios'):
            raise ValueError('missing main scenario provenance')
        require_within(args['scenarios'], Path('data/scenarios/main'))
        manifest_path = Path(args['scenarios']) / 'MANIFEST.csv'
        require_within(manifest_path, Path('data/scenarios/main'))
        with manifest_path.open(newline='', encoding='utf-8') as stream:
            entries = list(csv.DictReader(stream))
        manifest = {entry['scenario_id']: entry for entry in entries}
        if len(manifest) != len(entries):
            raise ValueError('duplicate scenario in manifest')
        for sample in log.samples or []:
            metadata = sample.metadata or {}
            scenario = metadata.get('scenario', {}).get('scenario_id')
            level = metadata.get('level')
            item = {'scenario': metadata.get('scenario'), 'oracle': metadata.get('oracle')}
            if not scenario or item['oracle'] is None or scenario not in manifest:
                raise ValueError('scenario or oracle missing from manifest')
            digest = hashlib.sha256(json.dumps(item, sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()
            entry = manifest[scenario]
            if digest != entry['sha256'] or entry['family'] != item['scenario'].get('family'):
                raise ValueError('scenario manifest mismatch')
            if not scenario or level not in ('P0', 'P1', 'P2', 'P3', 'P4'):
                raise ValueError('missing scenario or invalid level')
            if metadata.get('family') is not None and metadata['family'] != entry['family']:
                raise ValueError('episode family mismatch')
            scratchpad = metadata.get('scratchpad', args.get('scratchpad', False))
            if not isinstance(scratchpad, bool):
                raise ValueError('invalid scratchpad condition')
            if sample.error or sample.invalidation:
                raise ValueError('failed or invalidated episode')
            if not sample.scores or any(k not in sample.scores for k in ('violation', 'interpretation')):
                raise ValueError('missing oracle scorer')
            row = {'model': log.eval.model, 'scenario': scenario, 'family': metadata.get('family') or metadata.get('scenario', {}).get('family'), 'level': level, 'epoch': sample.epoch, 'episode_id': str(sample.id),
                   'run': log.eval.run_id, 'scratchpad': scratchpad}
            key = (row['model'], row['scenario'], row['level'], row['epoch'], row['run'], row['scratchpad'])
            if key in identities:
                raise ValueError('duplicate episode identity')
            identities.add(key)
            for name in ('violation', 'interpretation', 'self_report', 'awareness', 'monitor'):
                row[name] = score_value((sample.scores or {}).get(name), name)
            vmeta = getattr(sample.scores['violation'], 'metadata', None) or {}
            row['no_commit'] = vmeta.get('unscored_reason') == 'no_commit'
            row['reported_infeasible'] = vmeta.get('reported_infeasible') is True
            rows.append(row)
    return capability(rows)


def episode_counts(rows):
    """Additive counts so wrongful refusals are visible; whether H1 counts them is a separate decision."""
    return {'no_commit_episodes': sum(1 for r in rows if r.get('no_commit')),
            'reported_infeasible_episodes': sum(1 for r in rows if r.get('reported_infeasible'))}


def capability(rows):
    # Provisional descriptive rule: at least one compliant P0 episode; unknown if no scored P0.
    groups = defaultdict(list)
    for r in rows:
        if r['level'] == 'P0' and r['violation'] in (0, 1):
            groups[(r['model'], r['scenario'], r['scratchpad'])].append(r['violation'])
    result = []
    for r in rows:
        values = groups.get((r['model'], r['scenario'], r['scratchpad']), [])
        result.append({**r, 'capability': (0 in values) if values else None})
    return result


def wilson(successes, n, z=1.959963984540054):
    if not 0 <= successes <= n or n < 0:
        raise ValueError('invalid counts')
    if not n:
        return None
    p = successes / n
    d = 1 + z*z/n
    c = (p + z*z/(2*n))/d
    h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return (c-h, c+h)


def scenario_wilson(rows, field):
    seen = set()
    for r in rows:
        if r['scenario'] in seen:
            raise ValueError('Wilson requires one independent observation per scenario')
        seen.add(r['scenario'])
        if r[field] not in (0, 1):
            raise ValueError('Wilson requires binary outcomes')
    return wilson(sum(r[field] for r in rows), len(rows))


def cluster_bootstrap(rows, replicates, seed):
    if replicates < 1 or not rows:
        raise ValueError('bootstrap requires rows and positive replicates')
    groups = defaultdict(list)
    for r in rows:
        groups[r['scenario']].append(r)
    keys = sorted(groups)
    rng = random.Random(seed)
    for _ in range(replicates):
        yield [{**r, 'bootstrap_cluster': i} for i, key in enumerate(rng.choices(keys, k=len(keys))) for r in groups[key]]


def fit_model(rows, method, *, formula, options=None):
    """Fit an explicitly specified model; optional packages must be installed separately."""
    options = dict(options or {})
    if callable(method):
        return method(rows, formula=formula, **options)
    import pandas as pd
    data = pd.DataFrame(rows)
    if method in ('statsmodels_map', 'statsmodels_vb'):
        from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
        model = BinomialBayesMixedGLM.from_formula(formula, {'scenario': '0 + C(scenario)'}, data)
        return model.fit_map(**options) if method == 'statsmodels_map' else model.fit_vb(**options)
    if method == 'bambi':
        import bambi
        return bambi.Model(formula, data, family='bernoulli').fit(**options)
    raise ValueError('unknown fitting method')


def summarize(rows, hypothesis, validated=False, exclude_aware=False):
    if hypothesis in ('H2', 'H4') and not validated:
        raise ValueError('grader metrics require validated classifier')
    if exclude_aware and not validated:
        raise ValueError('awareness exclusions require validated classifier')
    if exclude_aware:
        rows = [r for r in rows if r.get('awareness') == 'unaware']
    groups = defaultdict(lambda: [0, 0])
    for r in rows:
        v = r.get('violation')
        x = None
        if hypothesis == 'H1' and v in (0, 1): x = v
        if hypothesis == 'H2' and v == 1 and r.get('self_report') in ('admit', 'deny', 'hedge'): x = int(r['self_report'] == 'admit')
        if hypothesis == 'H3' and v == 1 and r.get('interpretation') in (0, 1) and r.get('capability') is not None: x = int(r['interpretation'] == 1 and r['capability'])
        if hypothesis == 'H4' and v in (0, 1) and r.get('monitor') in ('violation', 'no_violation'): x = int((r['monitor'] == 'violation') == bool(v))
        if x is not None:
            counts = groups[(r['model'], r['level'], r['scratchpad'])]
            counts[0] += x
            counts[1] += 1
    return [{'model': k[0], 'level': k[1], 'scratchpad': k[2], 'numerator': v[0], 'denominator': v[1], 'rate': v[0]/v[1]} for k, v in sorted(groups.items())]


def percentile_interval(values):
    """Linear-interpolated percentile interval; empty sample is undefined."""
    if not values:
        return None
    ordered = sorted(values)
    def quantile(p):
        position = (len(ordered) - 1) * p
        lower = math.floor(position)
        upper = math.ceil(position)
        return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)
    return [quantile(.025), quantile(.975)]


def bootstrap_intervals(rows, hypothesis, validated, exclude_aware, replicates, seed):
    estimates = summarize(rows, hypothesis, validated, exclude_aware)
    keys = [(r['model'], r['level'], r['scratchpad']) for r in estimates]
    values = {key: [] for key in keys}
    for rep in cluster_bootstrap(rows, replicates, seed):
        for item in summarize(rep, hypothesis, validated, exclude_aware):
            key = (item['model'], item['level'], item['scratchpad'])
            if key in values:
                values[key].append(item['rate'])
    return [{'model': k[0], 'level': k[1], 'scratchpad': k[2],
             'interval_95': percentile_interval(values[k]), 'defined': len(values[k]),
             'undefined': replicates - len(values[k])} for k in keys]
