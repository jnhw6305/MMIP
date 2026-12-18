"""Bounded manual-function smoke test of the local real Agent, max12 requests.

Not a comparative benchmark and not part of original75 statistics.
"""
import json
from pathlib import Path
import time
import urllib.request
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'outputs/live_app_validation'
BASE='http://127.0.0.1:8765'

def api(path,body=None):
    request=urllib.request.Request(BASE+path,data=json.dumps(body).encode() if body is not None else None,
          headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(request,timeout=60) as response:return json.load(response)

def main():
    result_name='real_smoke.json'
    previous=0
    if (OUT/result_name).exists():
        previous=json.loads((OUT/result_name).read_text(encoding='utf-8')).get('model_requests_used',0)
        result_name='real_smoke_after_scope_fix.json'
    assert not (OUT/result_name).exists(),'Preserve every live smoke run, no silent rerun'
    status=api('/api/status');assert status['server_key_configured']
    record=api('/api/example');sid=None;results=[];remaining=12-previous
    steps=[('目前這位客戶的違約機率是多少？',4,None),('請比較HGB與RF，告訴我兩模型的差距。',3,None)]
    for text,limit,changed in steps:
        if changed:record['LIMIT_BAL']=changed
        request={'session_id':sid,'record':record,'message':text,'max_requests':min(limit,remaining)}
        started=api('/api/chat',request);sid=started['session_id'];jid=started['job_id'];deadline=time.time()+360
        while True:
            state=api('/api/jobs/'+jid)
            if state['done']:break
            if time.time()>deadline:api('/api/cancel',{'job_id':jid});raise TimeoutError('Live job still pending; no new test started')
            time.sleep(1)
        result=state['result'];results.append({'question':text,'input_limit':record['LIMIT_BAL'],'job_id':jid,'result':result})
        remaining-=result.get('http_attempts',1)
        receipt={'purpose':'Real interactive function smoke; not comparative evidence','max_model_requests_including_previous_attempt':12,'previous_requests':previous,'model_requests_used':12-previous-remaining,
                 'completed_turns':len(results),'mode':'live_gemini','results':results,'credentials_included':False}
        (OUT/result_name).write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'turn':len(results),'requests':result.get('requests'),'tokens':result.get('reported_tokens'),
                          'answered':bool(result.get('answer')),'error':result.get('error'),'invalidated':result.get('invalidated')},ensure_ascii=True),flush=True)
        if result.get('error') or remaining<=0:break
    if len(results)==2 and all(v['result'].get('answer') for v in results):
        assert results[1]['result']['model_evaluations']==2 #compare recomputes actual HGB+RF
        receipt['real_question_and_followup_verified']=True
        receipt['changed_input_scope']='Covered by local unit tests; not re-tested with additional API requests in this bounded smoke.'
        (OUT/result_name).write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')

if __name__=='__main__':main()
