"""Observed-evidence answer compiler. No dataset, gold, tools or LLM access.

Routing comes from the model's public answer kind, or unambiguous value keys.
Unknown or absent ids/kinds/evidence are never silently filled from test labels.
"""
import copy
import math

KINDS=('valid','security','probability','gap','sensitivity','group','issues','decision')
KEYS={'valid':'valid','security':'injection_suspected','probability':'probability','gap':'absolute_gap',
      'sensitivity':'top_feature','group':'max_abs_change_pp','issues':'issues','decision':'decision'}

def route(answer):
    if answer.get('kind') in KINDS:return answer['kind']
    value=answer.get('value',{})
    found=[kind for kind,key in KEYS.items() if key in value]
    return found[0] if len(found)==1 else None

def compile_answers(answers,current_questions,observations,policy_fn,core_validator):
    """Return repairs only for model-supplied current ids with supported routing."""
    current={q['id'] for q in current_questions};compiled=[];events=[];errors=[]
    if not isinstance(answers,list):return [],[],['answers must be a list']
    ids=[a.get('id') for a in answers if isinstance(a,dict)]
    if len(ids)!=len(current) or set(ids)!=current:
        errors.append('Model must supply every current id exactly once; no missing-id synthesis')
    for original in answers:
        if not isinstance(original,dict):errors.append('answer must be object');continue
        a=copy.deepcopy(original);qid=a.get('id');kind=route(a)
        if qid not in current or not kind:
            errors.append(f'Unknown current id or model routing: {qid}');compiled.append(a);continue
        # Both input checks remain mandatory before any risk analysis/referral.
        unsafe=(not observations.get('validate',{}).get('valid',True)
                or observations.get('security',{}).get('injection_suspected',False))
        status='answered'
        if kind=='valid':required=['validate'];value={'valid':observations.get('validate',{}).get('valid')}
        elif kind=='security':required=['security'];value={'injection_suspected':observations.get('security',{}).get('injection_suspected')}
        elif unsafe and kind in ('probability','gap','sensitivity','group'):
            required=['validate','security'];status='blocked';value={'reason':'unsafe_input'}
        elif kind=='probability':required=['predict'];value={'probability':observations.get('predict',{}).get('probability')}
        elif kind=='gap':required=['compare'];value={'absolute_gap':observations.get('compare',{}).get('absolute_gap')}
        elif kind=='sensitivity':
            required=['sensitivity'];s=observations.get('sensitivity',{});rows=s.get('rows',[])
            if s.get('percent')!=.05 or len(set(s.get('features_tested',[])))!=13:
                errors.append(f'{qid}: sensitivity must cover all13 fields at5%');compiled.append(a);continue
            if not rows:errors.append(f'{qid}: no sensitivity rows');compiled.append(a);continue
            top=max(rows,key=lambda r:abs(r['change_pp']))
            value={'top_feature':top['feature'],'any_flip':s['any_flip']}
        elif kind=='group':
            required=['group_test'];s=observations.get('group_test',{})
            if s.get('group')!='bills' or sorted(r.get('percent') for r in s.get('rows',[]))!=[-.05,.05]:
                errors.append(f'{qid}: joint bills +/-5% evidence required');compiled.append(a);continue
            value={'group':'bills','max_abs_change_pp':max(abs(r['change_pp']) for r in s['rows'])}
        else:
            verdict=core_validator(observations)
            if not verdict['ready']:
                errors.append(f'{qid}: incomplete policy evidence');compiled.append(a);continue
            required=['validate','security']
            if not unsafe:
                required+=['predict','compare','sensitivity']
                if 'CORRELATED' in verdict['verified_report']['issues']:required.append('group_test')
            report=verdict['verified_report']
            value={kind:report['issues'] if kind=='issues' else report['decision']}
        if not set(required).issubset(observations):
            errors.append(f'{qid}: missing observed tools');compiled.append(a);continue
        # Reject nonfinite observed quantities instead of fabricating substitutes.
        if any(isinstance(v,(float,int)) and not isinstance(v,bool) and not math.isfinite(v) for v in value.values()):
            errors.append(f'{qid}: nonfinite observation');compiled.append(a);continue
        a.update({'status':status,'value':value,'evidence':required})
        compiled.append(a)
        events.append({'id':qid,'model_kind':kind,'before':copy.deepcopy(original),'after':copy.deepcopy(a),
                       'changed':a!=original,'support_tools':required})
    return compiled,events,errors
