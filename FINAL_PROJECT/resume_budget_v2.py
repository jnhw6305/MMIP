"""Resume the frozen study; retain request failures that returned no model output.

Never restart a dialogue after any successful generation. Zero-output HTTP429 is
an unavailable request, not an Agent analysis, and consumes no successful-request
budget. Its raw record remains archived and reported separately.
"""
import argparse
import datetime
import json
import time
import benchmark_budget_v2 as study

def resume():
    study.check()
    history=study.OUT/'service_failures';history.mkdir(exist_ok=True)
    for path in sorted((study.OUT/'runs').glob('*.json')):
        run=json.loads(path.read_text(encoding='utf-8'))
        if run.get('error') and '429' in run['error']:
            assert run['llm_calls']==0 and run['tool_calls']==0 and not run['requests'],'Partially executed dialogue cannot be restarted'
            stamp=datetime.datetime.now().strftime('%Y%m%dT%H%M%S%f')
            path.rename(history/f'{path.stem}_{stamp}.json')
    study.run()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--not-before',help='ISO local datetime; no key saved');a=p.parse_args()
    if a.not_before:
        deadline=datetime.datetime.fromisoformat(a.not_before)
        while datetime.datetime.now()<deadline:
            time.sleep(min(30,(deadline-datetime.datetime.now()).total_seconds()))
    resume()
