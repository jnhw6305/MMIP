"""Credit task port of the authors' numbered ReAct loop.

Source: ysymyth/ReAct hotpotqa.ipynb, commit
6bdb3a1fd38b8188fc7ba4102969fe483df8fdc9 (MIT, retained in vendor/ReAct/LICENSE).
Adaptations: Gemini text completion, credit tools, JSON arguments, shared budgets.
"""
import copy
import json
import re
import time
import urllib.error
import urllib.request
from autonomous_agent import Gemini, ToolBox, TOOLS, MONEY, POLICY, CUSTOM, policy_from_observations

MAX_ACTIONS=9
MAX_REQUESTS=9
MAX_TOKENS=40000
DOMAIN=CUSTOM+'''\nAvoid duplicate verification calls when numerical evidence is already complete.
Submit your best proposal through finish; use optional verify only when it resolves
an actual uncertainty. Keep actions focused on evidence needed by the review policy.
'''
COMMON=POLICY.split('Tools are local calculations.')[0]+f'''\nUse interleaving numbered Thought, Action, Observation steps.
Each Thought must be one short action summary, not extended reasoning. Choose exactly one
Action per turn using tool_name[JSON object]. Tool results arrive as Observation.
Do not invent observations. Stop using finish[JSON final report].
Shared budget: {MAX_ACTIONS} actions including finish, {MAX_REQUESTS} LLM requests,
{MAX_TOKENS} cumulative reported tokens. You may call verify[proposed final report] to
check evidence and numerical policy before finish. No test answers are available.
'''


def compact(result,name):
    result=copy.deepcopy(result)
    if name=='sensitivity' and 'rows' in result:
        result['rows']=result['rows'][:3]
        result['note']='Top 3 absolute responses; any_flip covers every tested perturbation.'
    return result


def validate_evidence(obs,proposal=None):
    """Only use already observed tool evidence; never labels or test oracle."""
    missing=[]
    for name in ('validate','security'):
        if name not in obs:missing.append(name)
    unsafe=not obs.get('validate',{}).get('valid',True) or obs.get('security',{}).get('injection_suspected',False)
    if not unsafe:
        for name in ('predict','compare','sensitivity'):
            if name not in obs:missing.append(name)
        sens=obs.get('sensitivity',{})
        if 'sensitivity' in obs and (sens.get('percent')!=.05 or set(sens.get('features_tested',[]))!=set(MONEY)):
            missing.append('sensitivity: all monetary features at +/-5%')
        p=obs.get('predict',{})
        correlated=p.get('recent_utilization',0)>.8 and p.get('training_mean_bill_correlation',0)>.8
        if correlated and obs.get('group_test',{}).get('group')!='bills':missing.append('group_test: bills')
    if missing:return {'ready':False,'missing_evidence':missing}
    expected=policy_from_observations(obs)
    if unsafe:
        expected={**expected,'probability':-1,'issues':[i for i in expected['issues'] if i in ('DATA','INJECTION')],'decision':'ESCALATE'}
    expected['reason']='Report compiled from observed numerical evidence; '+','.join(expected['issues'])
    corrections=[]
    if proposal is not None:
        if proposal.get('decision')!=expected['decision']:corrections.append('decision')
        if set(proposal.get('issues',[]))!=set(expected['issues']):corrections.append('issues')
        if abs(float(proposal.get('probability',-9))-expected['probability'])>1e-4:corrections.append('probability')
    return {'ready':True,'verified_report':expected,'corrections':corrections}


def parse_action(text,step):
    match=re.search(r'Action\s*'+str(step)+r'\s*:\s*(\w+)\s*\[',text)
    if not match:raise ValueError('Expected numbered Action N: name[JSON]')
    tail=text[match.end():].lstrip()
    args,end=json.JSONDecoder().raw_decode(tail)
    if not tail[end:].lstrip().startswith(']'):raise ValueError('Missing action closing bracket')
    if not isinstance(args,dict):raise ValueError('Arguments must be object')
    allowed={s['name'] for s in TOOLS}|{'verify'}
    name=match.group(1);name=name[0].lower()+name[1:]
    if name not in allowed:raise ValueError('Tool not allowlisted')
    return name,args


class TextGemini(Gemini):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.usage=[]

    def complete(self,prompt,step,repair=False):
        stop=['\n'] if repair else [f'\nObservation {step}:']
        payload={'contents':[{'role':'user','parts':[{'text':prompt}]}],
                 'generationConfig':{'temperature':0,'maxOutputTokens':700,'stopSequences':stop}}
        req=urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent',
            data=json.dumps(payload).encode(),headers={'x-goog-api-key':self.key,'Content-Type':'application/json'})
        for attempt in range(3):
            delay=max(0,4.6-(time.perf_counter()-self.last_request))
            if delay:time.sleep(delay);self.wait_seconds+=delay
            self.last_request=time.perf_counter();self.attempts+=1
            try:
                with urllib.request.urlopen(req,timeout=45) as response:data=json.load(response)
                usage=data.get('usageMetadata',{})
                text=''.join(p.get('text','') for p in data['candidates'][0]['content']['parts'] if not p.get('thought'))
                self.usage.append({'usage':usage,'modelVersion':data.get('modelVersion'),'output':text})
                return text,usage
            except (urllib.error.HTTPError,TimeoutError,urllib.error.URLError) as exc:
                status=getattr(exc,'code',type(exc).__name__)
                self.transient_errors.append({'status':status,'attempt':attempt+1})
                if attempt<2 and (status in (429,503) or isinstance(exc,(TimeoutError,urllib.error.URLError))):
                    delay=30 if status==429 else 3*(attempt+1)
                    time.sleep(delay);self.wait_seconds+=delay;continue
                raise RuntimeError(f'Provider request failed: {status}') from None


def tool_description():
    definitions=copy.deepcopy(TOOLS)
    definitions.append({'name':'verify','description':'Validate proposed report using only already collected tool observations. Returns ready, missing evidence, verified report and corrections.','parameters':TOOLS[-1]['parameters']})
    return json.dumps(definitions,ensure_ascii=False)


def run_react(box,case,mode,client,examples):
    start=time.perf_counter();start_eval=box.model_evaluations
    wait0=client.wait_seconds;attempt0=client.attempts;error0=len(client.transient_errors);usage0=len(client.usage)
    obs={};trace=[];tokens=0;requests=0;bad_calls=0;final=None;error=None
    extra=DOMAIN if mode!='react' else ''
    prefix=COMMON+'\nTools: '+tool_description()+'\n'+extra+'\nExamples (training only):\n'+examples
    prompt=prefix+'\nNew case: '+json.dumps(case,ensure_ascii=False)+'\n'
    for step in range(1,MAX_ACTIONS+1):
        if requests>=MAX_REQUESTS or tokens>=MAX_TOKENS:break
        try:
            text,usage=client.complete(prompt+f'Thought {step}:',step)
            requests+=1;tokens+=usage.get('totalTokenCount',0)
            # As in authors' webthink loop, recover a malformed action with one
            # separate action-only completion, counted against the same budget.
            rendered=f'Thought {step}:'+text
            try:name,args=parse_action(rendered,step)
            except (ValueError,json.JSONDecodeError):
                bad_calls+=1
                if requests>=MAX_REQUESTS:raise ValueError('Malformed action and no repair budget')
                short=text.strip().split('\n')[0]
                action,usage=client.complete(prompt+f'Thought {step}: {short}\nAction {step}:',step,repair=True)
                requests+=1;tokens+=usage.get('totalTokenCount',0)
                rendered=f'Thought {step}: {short}\nAction {step}: '+action.strip()
                name,args=parse_action(rendered,step)
            # Some chat endpoints echo an Observation despite the stop marker.
            # Discard generated observations; only local tool output is appended.
            thought=rendered.split(f'Action {step}:')[0].strip()
            rendered=thought+f'\nAction {step}: {name}['+json.dumps(args)+']'
            tick=time.perf_counter();proposed=None;verification=None
            if name=='verify':
                result=validate_evidence(obs,args)
            elif name=='finish' and mode=='creditguard':
                # Custom contribution: compile/check final facts from collected
                # evidence, without reading case labels or recomputing hidden tools.
                proposed=copy.deepcopy(args);verification=validate_evidence(obs,args)
                if verification['ready']:
                    result=box.execute('finish',verification['verified_report'],case)
                else:result={'rejected_finish':True,**verification}
            else:
                result=compact(box.execute(name,args,case),name)
            trace.append({'step':step,'name':name,'args':args,'result':result,
                          'elapsed_ms':(time.perf_counter()-tick)*1000,'proposed_report':proposed,'verification':verification})
            if name not in ('finish','verify') and 'error' not in result:obs[name]=result
            prompt+=rendered+f'\nObservation {step}: '+json.dumps(result,ensure_ascii=False)+'\n'
            if name=='finish' and not result.get('rejected_finish'):
                final=result;break
        except Exception as exc:
            error=type(exc).__name__+': '+str(exc);break
    if final is None:error=error or 'Shared budget exhausted without accepted finish'
    elapsed=time.perf_counter()-start
    return {'case_id':case['case_id'],'mode':mode,'final':final,'error':error,'trace':trace,
            'requests':client.usage[usage0:],'llm_calls':requests,'total_tokens':tokens,
            'tool_calls':len(trace),'model_evaluations':box.model_evaluations-start_eval,
            'elapsed_s':elapsed,'rate_limit_wait_s':client.wait_seconds-wait0,
            'active_elapsed_s':elapsed-(client.wait_seconds-wait0),'http_attempts':client.attempts-attempt0,
            'transient_errors':client.transient_errors[error0:],'bad_calls':bad_calls,
            'transcript':prompt,'system_prefix':prefix,'model':client.model,
            'verifier_corrections':sum(len((s.get('verification') or {}).get('corrections',[])) for s in trace)}
