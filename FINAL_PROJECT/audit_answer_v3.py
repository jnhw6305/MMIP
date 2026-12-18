"""Rebuild every disclosed answer compilation from prior observed tools only."""
import argparse
import json
from collections import Counter
from answer_contract import compile_answers
from autonomous_agent import policy_from_observations
from react_credit import parse_action,validate_evidence
import benchmark_answer_v3
import benchmark_compact_v3

def audit(module):
    module.check();out=module.OUT
    episodes={e['episode_id']:e for e in json.loads((out/'episodes_public.json').read_text(encoding='utf-8'))}
    paths=list((out/'runs').glob('*.json'));expected=24 if module is benchmark_answer_v3 else 12
    assert len(paths)==expected
    matched=events=repairs=0;overshoots=[];versions=set();missing_finals=[]
    for path in sorted(paths):
        r=json.loads(path.read_text(encoding='utf-8'));obs={};request_index=0
        assert r['tool_calls']<=9 and r['llm_calls']<=9
        if r['total_tokens']>40000:overshoots.append({'file':path.name,'tokens':r['total_tokens']})
        for request in r['requests']:versions.add(request.get('modelVersion','unknown'))
        for step in r['trace']:
            found=False
            while request_index<len(r['requests']):
                text=r['requests'][request_index]['output'];request_index+=1
                for candidate in ['Thought '+str(step['step'])+':'+text,'Action '+str(step['step'])+': '+text]:
                    try:name,args=parse_action(candidate,step['step'])
                    except (ValueError,json.JSONDecodeError):continue
                    if name==step['name'] and args==step['args']:found=True;break
                if found:break
            assert found,path.name;matched+=1
            if step['name']=='finish' and r['mode']=='creditguard':
                questions=episodes[r['episode_id']]['turns'][step['turn']-1]['questions']
                answers,changes,errors=compile_answers(step['args'].get('answers',[]),questions,obs,policy_from_observations,validate_evidence)
                assert changes==step['answer_repairs']
                events+=len(changes);repairs+=sum(e['changed'] for e in changes)
                if not step['result'].get('rejected_finish'):
                    assert not errors and step['result']['answers']==answers
                    assert Counter(a['id'] for a in answers)==Counter(a['id'] for a in step['args']['answers'])
                    if step['turn']==3:
                        v=validate_evidence(obs,step['args']);assert v['ready']
                        for field in ['decision','issues','probability']:assert step['result'][field]==v['verified_report'][field]
            if step['name'] not in ['finish','verify'] and 'error' not in step['result']:obs[step['name']]=step['result']
        if any(t['final'] is None for t in r['turns']):missing_finals.append(path.name)
    receipt={'executions':expected,'provider_action_parameter_matches':matched,'compiled_answer_events':events,'changed_answers':repairs,
             'observed_only_compilation_replay_passed':True,'no_missing_id_synthesis_passed':True,'full_final_verifier_replay_passed':True,
             'frozen_code_data_models_passed':True,'provider_versions':sorted(versions),'token_overruns':overshoots,'dialogues_without_all_finishes':missing_finals}
    (out/'audit.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(receipt,ensure_ascii=True))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--compact',action='store_true');a=p.parse_args()
    audit(benchmark_compact_v3 if a.compact else benchmark_answer_v3)
