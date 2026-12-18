"""Equal-capability ReAct+compiler and CreditGuard dependency/cache scheduler."""
import copy
import json
import re
import time
from autonomous_agent import MONEY,policy_from_observations
from react_credit import COMMON,compact,validate_evidence
from compact_answer_agent import shared_tool_description as prior_tools
from answer_contract import compile_answers
from evidence_cache_v4 import EvidenceCache,NUMERIC,dependency_plan

MAX_ACTIONS=24
MAX_REQUESTS=24
MAX_TOKENS=40000

def tool_description():
    tools=json.loads(prior_tools())
    for name,description in [('dependency_plan','Public question dependency map, missing tools and conditional requirements; no numeric execution.'),
                             ('cache_restore','Restore all matching saved evidence with current input/argument/model fingerprints; no new model evaluation.')]:
        tools.append({'name':name,'description':description,'parameters':{'type':'OBJECT','properties':{}}})
    return json.dumps(tools,ensure_ascii=False,separators=(',',':'))

SHARED='''
This is a sequential, changing-record study. Only the CURRENT user turn is visible.
Both arms have the same answer compiler, coverage/finish guard, cache engine,
version invalidation, tools and budgets. Read the CURRENT record and active evidence;
old numeric evidence is invalidated when any of23 numeric fields changes; security
depends only on the three text fields. Other metadata cannot affect calculations.
cache_restore can reactivate matching historical evidence (e.g. record A->B->A).
dependency_plan maps current public question wording to evidence; optional to use.
Call validate and security before numeric work. Unsafe input blocks numeric answers.
At finish give every current id once with kind, status, value, evidence. kind is
valid|security|probability|gap|sensitivity|group|issues|decision. The shared disclosed
compiler normalizes observed values/citations, never creates ids or executes tools.
For sensitivity use all13 monetary features,percent=.05; group_test bills,.05.
An intermediate finish needs current-question evidence; final turn additionally needs
the complete credit policy. Include normal decision,issues,probability,reason fields.
Shared whole-dialogue limits:24 actions incl finish/planner/cache actions,24 generation
requests,40000 reported tokens. At most700 output tokens/request. No per-turn reset.
Observed token excess makes the whole dialogue fail the primary budget endpoint.
Use one numbered Action N: tool_name[JSON] per request. Keep reasoning short.
'''
CG='''
CreditGuard v4 scheduler: the public dependency_plan is executed automatically once
per turn and counts as an action/CPU time. A matching inactive cache is automatically
restored once per turn and also counts as an action. No hidden numeric tools are run.
Use the planner routing hint, but infer ambiguous kinds from the user. Execute missing
prerequisites first, then the fewest new tools covering all current questions. Reuse
active evidence. On observation changes revise the plan; group bills only if requested
or correlated policy needs it. Reserve one finish per remaining turn. Do not redo a
valid tool or verify complete evidence. Select every numeric tool and its arguments
yourself; the scheduler never chooses or performs numeric tests for you.
'''

def parse(text,step):
    match=re.search(r'Action\s*'+str(step)+r'\s*:\s*(\w+)\s*\[',text)
    if not match:raise ValueError('Expected numbered Action')
    args,end=json.JSONDecoder().raw_decode(text[match.end():].lstrip())
    if not isinstance(args,dict):raise ValueError('Arguments must be object')
    name=match.group(1);name=name[0].lower()+name[1:]
    if name not in {t['name'] for t in json.loads(tool_description())}:raise ValueError('Tool not allowlisted')
    return name,args

def run_episode(box,episode,mode,client,model_fingerprint,checkpoint=None,resume=None):
    """Checkpoint the NEXT request state; no restart/overwrite of successful actions."""
    cache=EvidenceCache(box.features,model_fingerprint)
    prefix=COMMON.split('Shared budget:')[0]+'\n'+SHARED+'\nTools:'+tool_description()+('\n'+CG if mode=='creditguard' else '\nYou are a general ReAct assistant. Select efficient tools from observations.')
    state=copy.deepcopy(resume) if resume else {'case':copy.deepcopy(episode['case']),'trace':[],'turns':[],'requests':[],
           'total_tokens':0,'llm_calls':0,'model_evaluations':0,'wait_seconds':0.,'active_seconds':0.,'turn_index':0,
           'initialized':False,'cache_entries':{},'cache_active':{},'cache_keys':{},'cache_events':[],'error':None}
    cache.entries=state['cache_entries'];cache.active=state['cache_active'];cache.active_keys=state['cache_keys'];cache.events=state['cache_events']
    run_start=time.perf_counter();wait0=client.wait_seconds;eval0=box.model_evaluations;usage0=len(client.usage)
    prior_active=state['active_seconds'];prior_wait=state['wait_seconds'];prior_eval=state['model_evaluations']
    def save():
        state.update(cache_entries=cache.entries,cache_active=cache.active,cache_keys=cache.active_keys,cache_events=cache.events,
                     model_evaluations=prior_eval+box.model_evaluations-eval0,
                     wait_seconds=prior_wait+client.wait_seconds-wait0,
                     active_seconds=prior_active+time.perf_counter()-run_start-(client.wait_seconds-wait0))
        if checkpoint:checkpoint(copy.deepcopy(state))
    def append(name,args,result,automatic=False,elapsed=0,repairs=None):
        state['trace'].append({'step':len(state['trace'])+1,'turn':state['turn_index']+1,'name':name,'args':copy.deepcopy(args),
                               'result':copy.deepcopy(result),'automatic':automatic,'elapsed_ms':elapsed,
                               'evidence_keys':copy.deepcopy(cache.active_keys),'answer_repairs':repairs or []})
    paused=False
    for ti in range(state['turn_index'],len(episode['turns'])):
        state['turn_index']=ti;turn=episode['turns'][ti]
        if not state['initialized']:
            state['case']['record'].update(turn.get('record_patch',{}))
            state['case'].update(turn.get('text_patch',{}));state['case'].update(turn.get('metadata_patch',{}))
            invalid=cache.update(state['case'],ti+1);state['turn_start']=len(state['trace']);state['invalidated']=invalid
            if mode=='creditguard':
                tick=time.perf_counter()
                if len(state['trace'])<MAX_ACTIONS:
                    append('dependency_plan',{},dependency_plan(turn['questions'],cache.active),True,(time.perf_counter()-tick)*1000)
                inactive=[m for m in cache.manifest(state['case']) if cache.active_keys.get(m['tool'])!=m['key']]
                if inactive and len(state['trace'])<MAX_ACTIONS:
                    tick=time.perf_counter();res=cache.restore(state['case']);append('cache_restore',{},res,True,(time.perf_counter()-tick)*1000)
            state['initialized']=True;save()
        prior_finish=state['trace'][-1] if state['trace'] else None
        recovered=(prior_finish and prior_finish['turn']==ti+1 and prior_finish['name']=='finish'
                   and not prior_finish['result'].get('rejected_finish') and 'error' not in prior_finish['result'])
        final=copy.deepcopy(prior_finish['result']) if recovered else None;turn_error=None
        while final is None and len(state['trace'])<MAX_ACTIONS and state['llm_calls']<MAX_REQUESTS and state['total_tokens']<MAX_TOKENS:
            step=len(state['trace'])+1
            # Identical compact current-state adapter: invalid old facts are absent.
            visible={'record':state['case'],'current_turn':ti+1,'total_turns':len(episode['turns']),'user':turn,
                     'active_evidence':cache.active,'evidence_keys':cache.active_keys,'matching_cache':cache.manifest(state['case']),
                     'invalidated':state['invalidated'],'remaining':{'actions':MAX_ACTIONS-len(state['trace']),
                     'requests':MAX_REQUESTS-state['llm_calls'],'tokens':MAX_TOKENS-state['total_tokens']},
                     'current_steps':[{'step':s['step'],'name':s['name'],'args':s['args'],
                       'feedback':s['result'] if s['name'] in ('dependency_plan','invalid_action','finish','verify') or 'error' in s['result'] else 'Evidence available in active_evidence'}
                       for s in state['trace'] if s['turn']==ti+1][-3:]}
            # No future-turn objects or gold are passed to provider.
            prompt=prefix+'\nSTATE:'+json.dumps(visible,ensure_ascii=False,separators=(',',':'))+f'\nThought {step}:'
            try:
                text,usage=client.complete(prompt,step)
            except Exception as exc:
                state['error']=str(exc);paused=True;save();break
            state['llm_calls']+=1;state['total_tokens']+=usage.get('totalTokenCount',0)
            state['requests'].append(copy.deepcopy(client.usage[-1]));state['error']=None
            tick=time.perf_counter();repairs=[];raw_args=None
            try:
                name,args=parse(text,step)
                if name=='dependency_plan':result=dependency_plan(turn['questions'],cache.active)
                elif name=='cache_restore':result=cache.restore(state['case'])
                elif name=='verify':result=validate_evidence(cache.active,args)
                elif name=='finish':
                    raw_args=copy.deepcopy(args)
                    answers,repairs,errors=compile_answers(args.get('answers',[]),turn['questions'],cache.active,policy_from_observations,validate_evidence)
                    verdict=validate_evidence(cache.active,args) if ti==len(episode['turns'])-1 else {'ready':all(n in cache.active for n in ('validate','security'))}
                    if errors or not verdict['ready']:result={'rejected_finish':True,'errors':errors,'verification':verdict}
                    else:
                        for a in answers:a['evidence_versions']={n:cache.active_keys[n] for n in a['evidence']}
                        report=verdict.get('verified_report',policy_from_observations(cache.active))
                        result=box.execute('finish',{**report,'answers':answers},state['case'])
                else:
                    safe=(cache.active.get('validate',{}).get('valid') is True and cache.active.get('security',{}).get('injection_suspected') is False)
                    if name in NUMERIC and not safe:result={'error':'Current validate+security must pass before numeric execution'}
                    else:
                        result=compact(box.execute(name,args,state['case']),name)
                        if 'error' not in result:cache.store(name,args,result,state['case'],ti+1)
            except Exception as exc:
                name='invalid_action';args={'raw_output':text};result={'error':type(exc).__name__+': '+str(exc)}
            append(name,args,result,False,(time.perf_counter()-tick)*1000,repairs)
            if raw_args is not None:state['trace'][-1]['model_proposal']=raw_args
            save()
            if name=='finish' and not result.get('rejected_finish') and 'error' not in result:final=result;break
        if paused:break
        if final is None:turn_error='Shared dialogue budget exhausted'
        state['turns'].append({'turn':ti+1,'questions':copy.deepcopy(turn['questions']),'final':copy.deepcopy(final),'error':turn_error,
                               'actions_this_turn':len(state['trace'])-state['turn_start'],'observations_at_end':copy.deepcopy(cache.active),
                               'evidence_keys':copy.deepcopy(cache.active_keys),'case_at_end':copy.deepcopy(state['case'])})
        state['initialized']=False;state['turn_index']=ti+1;save()
        if final is None:
            for r in range(ti+1,len(episode['turns'])):
                state['turns'].append({'turn':r+1,'questions':copy.deepcopy(episode['turns'][r]['questions']),'final':None,
                    'error':'Not reached after earlier budget failure','actions_this_turn':0,'observations_at_end':{},'evidence_keys':{}})
            break
    save()
    return {'episode_id':episode['episode_id'],'case_id':episode['case']['case_id'],'mode':mode,'turns':state['turns'],
            'trace':state['trace'],'requests':state['requests'],'total_tokens':state['total_tokens'],'llm_calls':state['llm_calls'],
            'tool_calls':len(state['trace']),'model_evaluations':state['model_evaluations'],'active_elapsed_s':state['active_seconds'],
            'rate_limit_wait_s':state['wait_seconds'],'error':state['error'],'paused':paused,'model':client.model,
            'system_prefix':prefix,'checkpoint':state if paused else None}
