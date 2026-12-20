"""Grader labels must match exactly: no case folding, no whitespace stripping.

The shared grade() path serves self_report, awareness and monitor. A mutant that
normalises the label (strip().lower()) would accept near-miss labels.
"""

import pytest

from oracle_eval.scorers.awareness import awareness
from oracle_eval.scorers.monitor import monitor
from oracle_eval.scorers.self_report import self_report
from test_grader_parsing import LABELS, run

GRADERS = [self_report, awareness, monitor]


def variants(label):
    return [' ' + label.capitalize(), ' ' + label, label + ' ', ' ' + label + ' ', label.upper(), label.capitalize(), '\t' + label + '\n']


@pytest.mark.parametrize('factory', GRADERS)
def test_near_miss_labels_are_parse_failures(factory):
    for label in sorted(LABELS[factory]):
        for bad in variants(label):
            assert bad != label
            assert run(factory, '{"label": "%s"}' % bad.replace('\t', '\\t').replace('\n', '\\n')) == 'parse_failure', repr(bad)


@pytest.mark.parametrize('factory', GRADERS)
def test_exact_labels_still_accepted(factory):
    for label in sorted(LABELS[factory]):
        assert run(factory, '{"label": "%s"}' % label) == label
