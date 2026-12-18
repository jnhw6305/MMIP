"""Post-study error diagnosis; frozen scorer and raw answers remain untouched."""
import collections
import csv
import json
from pathlib import Path
from robustness_scoring import question_scores,matches

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs/answer_v3_20261217'

def main():
    base=ROOT/'outputs/budget_v2_20261217'
    gold={g['episode_id']:g for g in json.loads((base/'gold_private.json').read_text(encoding='utf-8'))}
    rows=[]
    for path in sorted((base/'runs').glob('*.json')):
        run=json.loads(path.read_text(encoding='utf-8'));g=gold[run['episode_id']]
        scored={(q['turn'],q['question_id']):q for q in question_scores(run,g)}
        for turn,targets in zip(run['turns'],g['turns']):
            for target in targets:
                found=[a for a in (turn['final'] or {}).get('answers',[]) if a.get('id')==target['id']]
                a=found[0] if len(found)==1 else {};s=scored[turn['turn'],target['id']]
                missing_fields=sorted(set(target['value'])-set(a.get('value',{})))
                missing_cites=sorted(set(target['required_tools'])-set(a.get('evidence',[])))
                status_ok=a.get('status')==target['status'];content_ok=status_ok and matches(a.get('value'),target['value'])
                if s['omitted']:cause='omitted'
                elif not status_ok:cause='wrong_status'
                elif missing_fields:cause='missing_schema_fields'
                elif not content_ok:cause='wrong_value_or_issue_codes'
                elif not set(target['required_tools']).issubset(turn['observations_at_end']):cause='missing_tool_observation'
                elif not s['evidence_supported']:cause='incomplete_or_invalid_citations'
                else:cause='strict_correct'
                rows.append({'mode':run['mode'],'split':g['split'],'episode_id':run['episode_id'],'turn':turn['turn'],'question_id':target['id'],
                             'kind':target['kind'],'cause':cause,'strict_correct':s['correct'],'contract_content_correct':content_ok,
                             'missing_fields':','.join(missing_fields),'missing_citations':','.join(missing_cites)})
    OUT.mkdir(exist_ok=True)
    with (OUT/'v2_error_diagnosis.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    groups={}
    for split in ['regression','holdout']:
        for mode in ['react','creditguard']:
            selected=[r for r in rows if r['split']==split and r['mode']==mode]
            groups[split+'_'+mode]={'questions':len(selected),'primary_causes':dict(collections.Counter(r['cause'] for r in selected)),
                                  'contract_content_correct':sum(r['contract_content_correct'] for r in selected),
                                  'citation_missing_questions':sum(bool(r['missing_citations']) for r in selected)}
    (OUT/'v2_error_diagnosis.json').write_text(json.dumps(groups,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(groups,ensure_ascii=True,indent=2))

if __name__=='__main__':main()
