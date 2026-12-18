"""Replay frozen final verifier and match each real action to provider output."""
import json
from benchmark_budget_v2 import check,OUT
from react_credit import parse_action,validate_evidence

def main():
    check();actions=0;preserved=0;versions=set();overshoots=[]
    for path in sorted((OUT/'runs').glob('*.json')):
        r=json.loads(path.read_text(encoding='utf-8'))
        assert r['bad_calls']==0 and len(r['requests'])==len(r['trace'])==r['llm_calls']
        assert r['tool_calls']<=9 and r['llm_calls']<=9
        if r['total_tokens']>40000:overshoots.append(path.name)
        observations={}
        for request,step in zip(r['requests'],r['trace']):
            name,args=parse_action('Thought '+str(step['step'])+':'+request['output'],step['step'])
            assert name==step['name'] and args==step['args'],path.name
            actions+=1;versions.add(request.get('modelVersion','unknown'))
            if name not in ('finish','verify') and 'error' not in step['result']:observations[name]=step['result']
            if r['mode']=='creditguard' and name=='finish' and not step['result'].get('rejected_finish'):
                assert args['answers']==step['result']['answers'];preserved+=1
                if step['turn']==3:
                    v=validate_evidence(observations,args);assert v['ready']
                    for field in ['decision','issues','probability']:
                        assert step['result'][field]==v['verified_report'][field]
                else:assert step['result']['review_stage']=='provisional'
        assert all(t['final'] is not None for t in r['turns'])
    receipt={'executions':18,'provider_action_parameter_matches':actions,'accepted_creditguard_answer_lists_preserved':preserved,
             'final_full_verifier_replay_passed':True,'original_and_v2_frozen_manifests_passed':True,
             'provider_versions':sorted(versions),'reported_token_threshold_overshoots':overshoots,
             'archived_zero_output_service_failures':len(list((OUT/'service_failures').glob('*.json')))}
    (OUT/'audit.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(receipt,ensure_ascii=True))

if __name__=='__main__':main()
