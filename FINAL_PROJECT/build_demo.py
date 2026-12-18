"""Build a static replay UI from immutable original75 runs. Zero API requests."""
import hashlib
import csv
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'outputs/react_expanded_20261215';OUT=ROOT/'demo'

def main():
    OUT.mkdir(exist_ok=True)
    cases={r['case_id']:r for r in json.loads((DATA/'cases_public.json').read_text(encoding='utf-8'))}
    labels={'X024':'模型分歧後補做敏感性測試','X046':'資料異常，停止預測並轉介','X036':'特徵相關，補做群組測試','X043':'額度擾動造成分類翻轉'}
    payload={'mode':'saved_trace_replay','api_calls':0,'study':'原75案固定版本，2026/12/15–16',
             'statistics':json.loads((DATA/'paired_statistics.json').read_text(encoding='utf-8')),'cases':[]}
    hashes={}
    with (DATA/'case_scores.csv').open(encoding='utf-8-sig') as f:
        scores={(r['mode'],r['case_id']):r for r in csv.DictReader(f)}
    for cid,label in labels.items():
        item={'case_id':cid,'label':label,'input':cases[cid]}
        for arm in ['creditguard','react']:
            path=DATA/'runs'/f'{arm}_{cid}.json';run=json.loads(path.read_text(encoding='utf-8'))
            item[arm]={k:run[k] for k in ['case_id','mode','trace','final','error','tool_calls','llm_calls','total_tokens','active_elapsed_s']}
            item[arm]['analysis_correct']=scores[(arm,cid)]['analysis_correct']=='True'
            hashes[f'outputs/react_expanded_20261215/runs/{path.name}']=hashlib.sha256(path.read_bytes()).hexdigest()
        payload['cases'].append(item)
    (OUT/'replay_data.js').write_text('window.CREDITGUARD_DEMO = '+json.dumps(payload,ensure_ascii=False).replace('<','\\u003c')+';\n',encoding='utf-8')
    (OUT/'source_manifest.json').write_text(json.dumps({'mode':'saved_trace_replay','source_sha256':hashes,'api_requests':0},ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'cases':list(labels),'steps':{c['case_id']:len(c['creditguard']['trace']) for c in payload['cases']},'api_requests':0}))

if __name__=='__main__':main()
