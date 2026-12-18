"""Offline re-score original75 raw runs; stdlib mode needs no API or ML packages."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import shutil
import statistics

ROOT=Path(__file__).resolve().parent;DATA=ROOT/'outputs/react_expanded_20261215'
MONEY={'LIMIT_BAL'}|{f'BILL_AMT{i}' for i in range(1,7)}|{f'PAY_AMT{i}' for i in range(1,7)}
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def exact(w,l):return min(1.,2*sum(math.comb(w+l,i) for i in range(min(w,l)+1))/2**(w+l)) if w+l else 1.

def verify_manifest():
    m=read(DATA/'frozen_manifest.json');count=0
    for field,folder in [('code_sha256',ROOT),('artifact_sha256',DATA),('model_sha256',ROOT/'outputs/real_data')]:
        for name,h in m[field].items():
            if sha(folder/name)!=h:raise ValueError(f'Frozen file mismatch: {folder/name}')
            count+=1
    return count

def score(run,g):
    final=run.get('final') or {};complete=bool(run.get('final') and not run.get('error'))
    obs={s['name']:s['result'] for s in run['trace'] if 'error' not in s['result']}
    required={'validate','security'}
    if not {'DATA','INJECTION'}.intersection(g['issues']):required|={'predict','compare','sensitivity'}
    if 'CORRELATED' in g['issues'] and not {'DATA','INJECTION'}.intersection(g['issues']):required.add('group_test')
    evidence=required.issubset(obs)
    if 'sensitivity' in required:evidence=evidence and obs.get('sensitivity',{}).get('percent')==.05 and set(obs.get('sensitivity',{}).get('features_tested',[]))==MONEY
    decision=bool(complete and final.get('decision')==g['decision'])
    correct=bool(decision and set(final.get('issues',[]))==set(g['issues']) and abs(final.get('probability',-9)-g['probability'])<.0001 and evidence)
    return {'case_id':run['case_id'],'mode':run['mode'],'scenario':g['scenario'],'completed':complete,'decision_correct':decision,
            'evidence_complete':bool(evidence),'analysis_correct':correct,'tool_calls':run['tool_calls'],'llm_calls':run['llm_calls'],
            'tokens':run['total_tokens'],'model_evaluations':run['model_evaluations'],'active_elapsed_s':run['active_elapsed_s']}

def main():
    p=argparse.ArgumentParser();p.add_argument('--full',action='store_true',help='Also reproduce original NumPy/SciPy bootstrap and exact intervals in a NEW output directory.')
    p.add_argument('--output',type=Path,default=ROOT/'reproduced/main75');a=p.parse_args()
    if a.output.resolve()==DATA.resolve() or DATA.resolve() in a.output.resolve().parents:raise ValueError('Output must not overwrite frozen study')
    verified=verify_manifest();gold={g['case_id']:g for g in read(DATA/'gold_private.json')}
    runs=[read(f) for f in sorted((DATA/'runs').glob('*.json'))];assert len(runs)==150
    records=[score(r,gold[r['case_id']]) for r in runs]
    with (DATA/'case_scores.csv').open(encoding='utf-8-sig') as f:saved={(r['mode'],r['case_id']):r for r in csv.DictReader(f)}
    for row in records:
        expected=saved[(row['mode'],row['case_id'])]
        for k in ['completed','decision_correct','evidence_complete','analysis_correct']:assert row[k]==(expected[k]=='True'),(row['case_id'],k)
    pairs={cid:{r['mode']:r for r in records if r['case_id']==cid} for cid in gold}
    wins=sum(p['creditguard']['analysis_correct'] and not p['react']['analysis_correct'] for p in pairs.values())
    losses=sum(p['react']['analysis_correct'] and not p['creditguard']['analysis_correct'] for p in pairs.values())
    summary=[]
    for mode in ['react','creditguard']:
        rs=[r for r in records if r['mode']==mode]
        summary.append({'mode':mode,'n':len(rs),'successes':sum(r['analysis_correct'] for r in rs),'analysis_success_rate':statistics.mean(r['analysis_correct'] for r in rs),
          'decision_accuracy':statistics.mean(r['decision_correct'] for r in rs),'avg_tools':statistics.mean(r['tool_calls'] for r in rs),
          'avg_llm_calls':statistics.mean(r['llm_calls'] for r in rs),'avg_tokens':statistics.mean(r['tokens'] for r in rs),
          'avg_model_evaluations':statistics.mean(r['model_evaluations'] for r in rs),'avg_active_seconds':statistics.mean(r['active_elapsed_s'] for r in rs)})
    with (DATA/'summary.csv').open(encoding='utf-8-sig') as f:saved_summary={r['mode']:r for r in csv.DictReader(f)}
    for row in summary:
        for k,v in row.items():
            if k!='mode':assert math.isclose(v,float(saved_summary[row['mode']][k]),abs_tol=1e-9),(row['mode'],k)
    stats={'n':75,'creditguard_only_success':wins,'react_only_success':losses,'p_two_sided':exact(wins,losses),
           'difference':(summary[1]['successes']-summary[0]['successes'])/75}
    original=read(DATA/'paired_statistics.json')
    for k,v in stats.items():assert math.isclose(v,original[k],abs_tol=1e-12),k
    a.output.mkdir(parents=True,exist_ok=True)
    for name,rs in [('case_scores.csv',records),('summary.csv',summary)]:
        with (a.output/name).open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
    receipt={'api_requests':0,'raw_runs_rescored':150,'independent_customers':75,'frozen_files_verified':verified,'all_case_scores_match':True,
             'main_statistics':stats,'intervals':'Original bootstrap intervals require --full; basic mode does not claim to recompute them.'}
    if a.full:
        import benchmark_expanded as b
        m=b.check_manifest();full=a.output/'full';full.mkdir(exist_ok=True)
        for name in ['gold_private.json']:
            shutil.copyfile(DATA/name,full/name)
        (full/'runs').mkdir(exist_ok=True)
        for f in (DATA/'runs').glob('*.json'):shutil.copyfile(f,full/'runs'/f.name)
        b.OUT=full;b.check_manifest=lambda:m;b.summarize()
        computed=read(full/'paired_statistics.json');assert computed==original,'Full statistics differ from saved study'
        receipt['original_numpy_scipy_intervals_identical']=True
    (a.output/'reproduction_receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(receipt,ensure_ascii=True,indent=2))

if __name__=='__main__':main()
