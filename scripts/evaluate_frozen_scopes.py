"""Replay saved failures with the current verified joint repair scope."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from memory_system.coordination import Plan
from memory_system.intervention import choose_review_scope, write_json
from memory_system.repair_scopes import RepairTarget
from memory_system.review_domains import get_review_adapter


def assess_snapshot(document, capacity):
    adapter = get_review_adapter(document['environment'])
    plans = [Plan(**plan) for plan in document['plans']]
    observations = adapter.restore(document['snapshot'])
    report = adapter.generate(plans, observations, max_scope_agents=capacity)
    selected = report['selected']
    result = None
    if selected:
        targets = [RepairTarget(**target) for target in report['targets']
                   if target['target_id'] in selected['covered_targets']]
        domains = {int(key): tuple(Plan(**plan) for plan in options) for key, options in report['domains'].items()}
        result = adapter.verify(plans, observations, targets,
                                [Plan(**edit) for edit in selected['edits']], domains)
    return {'step': document['step'], 'environment': document['environment'], 'capacity': capacity,
            'targets': len(report['targets']), 'review_agents': choose_review_scope(report, capacity),
            'selected': selected, 'has_witness': selected is not None,
            'target_coverage': len(result.covered_targets) if result else 0,
            'joint_status': result.status if result else report['status'],
            'search_seconds': report['elapsed_seconds'], 'assignments_evaluated': report['assignments_evaluated']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True, help='Episode or experiment directory containing failures/*.json')
    parser.add_argument('--capacities', type=int, nargs='+', default=[1, 2])
    parser.add_argument('--output', default='results/frozen_scope_validation.json')
    args = parser.parse_args()
    rows = []
    for path in sorted(Path(args.input).rglob('failures/step_*.json')):
        document = json.loads(path.read_text(encoding='utf-8'))
        for capacity in args.capacities:
            rows.append({'snapshot': str(path), **assess_snapshot(document, capacity)})
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    write_json(output, rows)
    print(f'Saved {len(rows)} snapshot validations to {output}')


if __name__ == '__main__':
    main()
