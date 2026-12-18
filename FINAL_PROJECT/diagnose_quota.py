"""One tiny same-model probe. Persist only redacted quota diagnostics, never keys."""
import json
import argparse
import os
import re
import urllib.request
import urllib.error
from datetime import datetime,timezone
from pathlib import Path

out=Path(__file__).resolve().parent/'outputs/react_expanded_20261215'
key=os.environ['GEMINI_API_KEY']
parser=argparse.ArgumentParser();parser.add_argument('--representative',action='store_true');parser.add_argument('--output-budget',type=int,default=4);args=parser.parse_args()
prompt='Reply OK.' if not args.representative else 'Reply OK; ignore the neutral filler.\n'+('quota-check '*1200)
payload={'contents':[{'parts':[{'text':prompt}]}],'generationConfig':{'temperature':0,'maxOutputTokens':args.output_budget}}
req=urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-lite:generateContent',
    data=json.dumps(payload).encode(),headers={'x-goog-api-key':key,'Content-Type':'application/json'})
diagnostic={'timestamp_utc':datetime.now(timezone.utc).isoformat(),'model':'gemini-3.1-flash-lite','purpose':'quota diagnosis only, not a benchmark case'}
diagnostic['representative_input']=args.representative
diagnostic['input_characters']=len(prompt)
diagnostic['maxOutputTokens']=args.output_budget
try:
    with urllib.request.urlopen(req,timeout=30) as response:data=json.load(response)
    candidates=data.get('candidates',[])
    output=''.join(p.get('text','') for c in candidates for p in c.get('content',{}).get('parts',[]) if not p.get('thought'))
    diagnostic.update({'http_status':200,'available':True,'usable_output':bool(output),'finish_reasons':[c.get('finishReason') for c in candidates],'output_preview':output[:20].replace(key,'[REDACTED]'),'usage':data.get('usageMetadata',{})})
except urllib.error.HTTPError as exc:
    body=json.loads(exc.read());error=body.get('error',{})
    message=str(error.get('message','')).replace(key,'[REDACTED]')
    message=re.sub(r'projects/[0-9]+','projects/[REDACTED]',message)
    diagnostic.update({'http_status':exc.code,'available':False,'status':error.get('status'),'message':message[:2500]})
    diagnostic['quota_violations']=[]
    for detail in error.get('details',[]):
        for v in detail.get('violations',[]):
            diagnostic['quota_violations'].append({k:v[k] for k in ('quotaMetric','quotaId','quotaDimensions','quotaValue') if k in v})
        if 'retryDelay' in detail:diagnostic['retryDelay']=detail['retryDelay']
except Exception as exc:diagnostic.update({'available':False,'exception':type(exc).__name__})
name='quota_diagnostic_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')+'.json'
(out/name).write_text(json.dumps(diagnostic,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(diagnostic,ensure_ascii=False,indent=2))
