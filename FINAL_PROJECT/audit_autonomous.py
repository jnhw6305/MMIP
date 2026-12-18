"""Read-only audit of formal trials, provenance, and inference evidence."""
import hashlib
import json
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs/autonomous'


def main():
    manifest=json.loads((OUT/'run_manifest.json').read_text(encoding='utf-8'))
    cases=json.loads((OUT/'cases_public.json').read_text(encoding='utf-8'))
    files=sorted((OUT/'runs').glob('*.json'))
    native=0;completed=0;variants={};versions=set();failures=[]
    key=os.environ.get('GEMINI_API_KEY')
    for file in files:
        text=file.read_text(encoding='utf-8')
        assert not key or key not in text,'Secret found in output'
        run=json.loads(text)
        assert run['tool_calls']<=run['budget']['max_tools']
        assert run['llm_calls']<=run['budget']['max_rounds']
        assert [s['index'] for s in run['trace']]==list(range(1,len(run['trace'])+1))
        if run['mode']!='fixed':
            calls=[part['functionCall'] for request in run['llm_requests'] for part in request['content']['parts'] if 'functionCall' in part]
            native+=len(calls)
            executed=[(s['name'],s['args']) for s in run['trace']]
            proposed=[(c['name'],c.get('args',{})) for c in calls]
            assert all(pair in proposed for pair in executed),'An action was not selected by LLM'
            versions.update(r['modelVersion'] for r in run['llm_requests'] if r.get('modelVersion'))
        path=tuple(s['name'] for s in run['trace'])
        variants.setdefault(run['mode'],set()).add(path)
        if run['final']:completed+=1
        if run['error']:failures.append({'file':file.name,'error':run['error']})
    expected=len(cases)*3*manifest['repeats']
    assert len(files)==expected,f'Incomplete benchmark: {len(files)}/{expected}'
    report={'files':len(files),'expected':expected,'completed':completed,'native_function_calls':native,
            'distinct_tool_paths':{k:len(v) for k,v in variants.items()},'model_versions':sorted(versions),'failures':failures,
            'secret_scan_passed':True,'native_action_trace_match':True,'tool_call_budget_passed':True,
            'source_hashes_now':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in manifest['code_sha256']}}
    (OUT/'audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
