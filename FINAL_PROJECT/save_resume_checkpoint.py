"""Operational progress only: no endpoint grading or interim significance test."""
import hashlib
import json
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path

root=Path(__file__).resolve().parent
out=root/'outputs/react_expanded_20261215'
schedule=json.loads((out/'schedule.json').read_text(encoding='utf-8'))
receipt=json.loads((out/'schedule_receipt.json').read_text(encoding='utf-8'))
runs=[json.loads(p.read_text(encoding='utf-8')) for p in (out/'runs').glob('*.json')]
seen={(r['mode'],r['case_id']) for r in runs}
complete=sum(r['final'] is not None and r['error'] is None for r in runs)
errors=[{'mode':r['mode'],'case_id':r['case_id'],'error':r['error']} for r in runs if r['error']]
checkpoint={'snapshot_utc':datetime.now(timezone.utc).isoformat(),'status':'paused_daily_quota',
            'planned_independent_customers':75,'planned_analyses':150,'executed_analyses':len(runs),
            'normally_finished_workflows':complete,'service_failures':errors,
            'unstarted_analyses':[r for r in schedule if (r['mode'],r['case_id']) not in seen],
            'counts_are_execution_status_not_correctness':True,'interim_confirmatory_p_value_generated':False,
            'daily_limit_returned_by_provider':500,'scheduled_resume_at':receipt['next_run'],
            'backend':receipt['backend'],'task_name':receipt['task_name'],
            'preserve_failed_runs':True,'frozen_manifest_sha256':hashlib.sha256((out/'frozen_manifest.json').read_bytes()).hexdigest()}
(out/'pause_resume_checkpoint.json').write_text(json.dumps(checkpoint,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:checkpoint[k] for k in ['executed_analyses','normally_finished_workflows','scheduled_resume_at','interim_confirmatory_p_value_generated']}))
print('Unstarted:',len(checkpoint['unstarted_analyses']),'Service failures:',len(errors))
