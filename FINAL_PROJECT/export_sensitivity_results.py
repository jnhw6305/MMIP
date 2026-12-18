"""Export sensitivity evidence already observed by CreditGuard; no extra tests."""
import csv
import json
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parent / 'outputs/react_expanded_20261215'


def main():
    rows = []
    for path in sorted((OUT / 'runs').glob('creditguard_*.json')):
        run = json.loads(path.read_text(encoding='utf-8'))
        for step in run['trace']:
            if step['name'] != 'sensitivity' or 'error' in step['result']:
                continue
            result = step['result']
            if not result.get('rows'):
                continue
            strongest = max(result['rows'], key=lambda r: abs(r['change_pp']))
            rows.append({'case_id': run['case_id'], 'step': step['step'],
                         'features_tested': len(result['features_tested']),
                         'perturbation_percent': result['percent'],
                         'any_class_flip': result['any_flip'],
                         'top_feature': strongest['feature'],
                         'top_direction': strongest['percent'],
                         'top_probability': strongest['probability'],
                         'top_change_pp': strongest['change_pp'],
                         'top_row_flipped': strongest['flipped'],
                         'trace_file': path.name})
    assert len(rows) == len({r['case_id'] for r in rows}), 'Summarize repeated tests explicitly'
    assert all(r['features_tested'] == 13 and r['perturbation_percent'] == .05 for r in rows)
    with (OUT / 'sensitivity_evidence.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    summary = {'source': 'CreditGuard observed sensitivity tool results only; no additional model calls',
               'tested_customers': len(rows), 'any_flip_customers': sum(r['any_class_flip'] for r in rows),
               'features_per_customer': 13, 'monetary_perturbation': '+/-5%',
               'top_feature_counts_ties_first_recorded': dict(Counter(r['top_feature'] for r in rows)),
               'largest_observed_response': max(rows, key=lambda r: abs(r['top_change_pp'])),
               'scope': 'Conditional on the 43 customers actually tested by CreditGuard; not population/global importance. Top-feature ties retain first recorded row. Sensitivity is not causal.'}
    (OUT / 'sensitivity_summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
