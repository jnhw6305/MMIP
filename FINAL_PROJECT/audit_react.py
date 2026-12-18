"""Audit completed source-pinned ReAct trials without issuing model calls."""
import hashlib
import json
import os
import platform
from pathlib import Path
from react_credit import MAX_ACTIONS,MAX_REQUESTS,parse_action

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs/react_port'


def main():
    manifest=json.loads((OUT/'run_manifest.json').read_text(encoding='utf-8'))
    for name,expected in manifest['code_sha256'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected, 'Frozen source changed: '+name
    for name,expected in manifest['artifact_sha256'].items():
        assert hashlib.sha256((OUT/name).read_bytes()).hexdigest()==expected, 'Frozen artifact changed: '+name
    gold=json.loads((OUT/'gold_private.json').read_text(encoding='utf-8'))
    old=json.loads((ROOT/'outputs/autonomous/gold_private.json').read_text(encoding='utf-8'))
    assert not {g['source_ID'] for g in gold}&{g['source_ID'] for g in old}
    runs=list((OUT/'runs').glob('*.json'));assert len(runs)==60
    key=os.environ.get('GEMINI_API_KEY');versions=set();paths={};corrections=[];errors=[]
    for path in runs:
        raw=path.read_text(encoding='utf-8');assert not key or key not in raw
        run=json.loads(raw)
        assert run['tool_calls']<=MAX_ACTIONS and run['llm_calls']<=MAX_REQUESTS
        paths.setdefault(run['mode'],set()).add(tuple(s['name'] for s in run['trace']))
        if run['mode']!='fixed':
            for request in run['requests']:
                if request.get('modelVersion'):versions.add(request['modelVersion'])
            outputs='\n'.join(r['output'] for r in run['requests'])
            for step in run['trace']:
                found=False
                for request in run['requests']:
                    for text in [request['output'],f'Action {step["step"]}: '+request['output']]:
                        try:name,args=parse_action(text,step['step'])
                        except (ValueError,json.JSONDecodeError):continue
                        if name==step['name'] and args==step['args']:found=True
                assert found,'Executed action not present in provider responses'
                if step.get('proposed_report') is not None:
                    corrections.append({'case_id':run['case_id'],'fields':step['verification'].get('corrections',[]),
                                        'ready':step['verification']['ready']})
        if run['error']:errors.append({'file':path.name,'error':run['error']})
    report={'frozen_source_hashes_passed':True,'frozen_case_and_prompt_hashes_passed':True,
            'prior_customer_overlap':0,'runs':len(runs),'unique_customers':len(gold),
            'tool_and_request_budget_passed':True,'secret_scan_passed':True,
            'provider_versions':sorted(versions),'distinct_paths':{k:len(v) for k,v in paths.items()},
            'verification_events':corrections,'errors':errors}
    import numpy,pandas,scipy,sklearn,joblib,threadpoolctl
    report['runtime']={'python':platform.python_version(),'platform':platform.platform(),
                       **{m.__name__:m.__version__ for m in [numpy,pandas,scipy,sklearn,joblib,threadpoolctl]}}
    (OUT/'audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
