"""Two bounded real cloud turns, separate from all benchmark statistics."""
import argparse
import json
from pathlib import Path
import time
from urllib.request import Request,urlopen

BASE='https://creditguard-agent.onrender.com'
OUT=Path(__file__).resolve().parent/'outputs/public_deployment_20261218/real_live_receipt.json'
def api(path,body=None):
    request=Request(BASE+path,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json'})
    with urlopen(request,timeout=60) as response:return json.load(response)
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--after-timeout-fix',action='store_true');args=parser.parse_args()
    global OUT
    previous=0
    if args.after_timeout_fix:
        old=json.loads(OUT.read_text(encoding='utf8'))
        if old['completed_turns']!=0 or old['results'][0]['result']['error']['code']!='503':raise RuntimeError('Unexpected prior result; inspect before any rerun.')
        previous=old['model_requests'];OUT=OUT.with_name('real_live_receipt_after_timeout_fix.json')
        if previous!=3:raise RuntimeError('Unexpected prior request count; inspect budget.')
    if OUT.exists():raise RuntimeError('Existing cloud test retained; refusing an unplanned rerun.')
    status=api('/api/status')
    if not status.get('server_key_configured'):raise RuntimeError('Cloud GEMINI_API_KEY is not configured; no model request sent.')
    record=api('/api/example');sid=None
    receipt={'url':BASE,'purpose':'Two real functional cloud turns, not comparative research','max_requests_including_previous_attempt':10,'previous_attempt_requests':previous,'results':[]}
    OUT.parent.mkdir(parents=True,exist_ok=True)
    plan=[('目前這位客戶的違約機率是多少？',5 if previous else 6),('請比較HGB與RF，告訴我兩模型的差距。',2 if previous else 4)]
    for message,budget in plan:
        started=api('/api/chat',{'message':message,'record':record,'session_id':sid,'max_requests':budget})
        sid=started['session_id'];deadline=time.monotonic()+360
        receipt['session_id']=sid
        while time.monotonic()<deadline:
            state=api('/api/jobs/'+started['job_id'])
            if state['done']:break
            time.sleep(1)
        else:raise TimeoutError('Cloud analysis exceeded functional test time limit.')
        receipt['results'].append({'question':message,'max_requests':budget,'job_id':started['job_id'],'result':state['result']})
        receipt['model_requests']=sum(r['result'].get('http_attempts',0) for r in receipt['results'])
        receipt['completed_turns']=sum(bool(r['result'].get('answer')) for r in receipt['results'])
        OUT.write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf8')
        print(json.dumps({'completed':bool(state['result'].get('answer')),'requests':state['result'].get('requests'),'error':state['result'].get('error')},ensure_ascii=True),flush=True)
        if not state['result'].get('answer'):break
    print(json.dumps({'completed_turns':receipt['completed_turns'],'model_requests':receipt['model_requests']},ensure_ascii=True))
if __name__=='__main__':main()
