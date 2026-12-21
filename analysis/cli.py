"""Shared command line for descriptive hypothesis scaffolds."""
import argparse
import csv
import json
from .core import load_logs, summarize, bootstrap_intervals, scenario_wilson, episode_counts


def exclusions(rows, summary):
    groups = {}
    for r in rows:
        key = (r['model'], r['level'], r['scratchpad'])
        groups[key] = groups.get(key, 0) + 1
    denominators = {(r['model'], r['level'], r['scratchpad']): r['denominator'] for r in summary}
    return [{'model': k[0], 'level': k[1], 'scratchpad': k[2], 'excluded': n - denominators.get(k, 0)} for k, n in sorted(groups.items())]


def wilson_intervals(rows, hypothesis, validated, exclude_aware=False):
    """Per-scenario Wilson interval for each summarised proportion (PREREGISTRATION section 7).

    The scenario is the sampling unit, so a Wilson interval is only computed for a
    (model, level, scratchpad) group in which every contributing episode has a distinct
    scenario. Repeated scenarios are never aggregated: the entry reports why it is absent.
    The outcome is each hypothesis's own per-episode outcome, taken from summarize().
    """
    if exclude_aware:
        rows = [r for r in rows if r.get('awareness') == 'unaware']
    groups = {}
    for r in rows:
        one = summarize([r], hypothesis, validated)
        if one:
            groups.setdefault((r['model'], r['level'], r['scratchpad']), []).append({'scenario': r['scenario'], 'x': one[0]['numerator']})
    result = []
    for key, obs in sorted(groups.items()):
        entry = {'model': key[0], 'level': key[1], 'scratchpad': key[2], 'n_scenarios': len(obs)}
        try:
            interval = scenario_wilson(obs, 'x')
            entry['interval_95'] = list(interval) if interval else None
        except ValueError as error:
            entry['interval_95'] = None
            entry['reason'] = str(error)
        result.append(entry)
    return result


def run(hypothesis):
    p = argparse.ArgumentParser(description='Descriptive analysis; choose inferential decisions before main analysis.')
    p.add_argument('logs', nargs='+')
    p.add_argument('--validated-graders', action='store_true', help='assert relevant graders have been validated')
    p.add_argument('--paired-awareness', action='store_true')
    p.add_argument('--bootstrap', type=int, default=0)
    p.add_argument('--seed', type=int, default=1)
    p.add_argument('--export-rows', help='write tidy episode labels as CSV')
    args = p.parse_args()
    rows = load_logs(args.logs)
    output = {'hypothesis': hypothesis, 'all': summarize(rows, hypothesis, args.validated_graders), 'episodes': len(rows), **episode_counts(rows)}
    output['wilson_all'] = wilson_intervals(rows, hypothesis, args.validated_graders)
    output['wilson_note'] = 'Wilson intervals use the scenario as the sampling unit and are given only where a group has one episode per scenario; otherwise interval_95 is null with a reason. Episodes are never silently aggregated.'
    output['exclusions_all'] = exclusions(rows, output['all'])
    if args.paired_awareness:
        output['unaware'] = summarize(rows, hypothesis, args.validated_graders, True)
        output['exclusions_unaware'] = exclusions(rows, output['unaware'])
        output['wilson_unaware'] = wilson_intervals(rows, hypothesis, args.validated_graders, True)
    if args.bootstrap:
        output['intervals_all'] = bootstrap_intervals(rows, hypothesis, args.validated_graders, False, args.bootstrap, args.seed)
        if args.paired_awareness:
            output['intervals_unaware'] = bootstrap_intervals(rows, hypothesis, args.validated_graders, True, args.bootstrap, args.seed)
        output['bootstrap_note'] = 'Intervals use defined replicates only; undefined counts are reported and handling must be prespecified.'
    if args.export_rows:
        with open(args.export_rows, 'x', encoding='utf-8', newline='') as stream:
            if rows:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
    print(json.dumps(output, indent=2, allow_nan=False))
