"""Shared cache capability and public dependency planner; no dataset/gold access."""
import copy
import hashlib
import json
import re

NUMERIC=('predict','compare','sensitivity','group_test')
TOOLS=('validate','security')+NUMERIC
TEXT_FIELDS=('customer_note','external_document','tool_extra')

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def normalize(name,args):
    if name=='sensitivity':
        return {'features':sorted(args.get('features') or ['LIMIT_BAL']+[f'BILL_AMT{i}' for i in range(1,7)]+[f'PAY_AMT{i}' for i in range(1,7)]),'percent':float(args.get('percent',.05))}
    if name=='group_test':return {'group':args.get('group'),'percent':float(args.get('percent',.05))}
    return {}

class EvidenceCache:
    """Both arms use identical fingerprints, active invalidation and restore API."""
    def __init__(self,features,model_fingerprint):
        self.features=tuple(features);self.model_fingerprint=model_fingerprint
        self.entries={};self.active={};self.active_keys={};self.events=[]

    def key(self,name,args,case):
        # Conservatively all 23 raw inputs: engineered model features can use all.
        dependency=({f:case['record'].get(f,{'absent':True}) for f in self.features} if name!='security'
                    else {f:case.get(f,'') for f in TEXT_FIELDS})
        return digest({'tool':name,'args':normalize(name,args),'inputs':dependency,
                       'model':self.model_fingerprint if name in NUMERIC else 'input-check-v1'})

    def update(self,case,turn):
        invalid=[]
        for name,key in list(self.active_keys.items()):
            entry=self.entries[key]
            if self.key(name,entry['args'],case)!=key:
                invalid.append(name);self.active.pop(name,None);self.active_keys.pop(name,None)
        self.events.append({'turn':turn,'invalidated':invalid})
        return invalid

    def store(self,name,args,result,case,turn):
        key=self.key(name,args,case)
        self.entries[key]={'tool':name,'args':normalize(name,args),'result':copy.deepcopy(result),'source_turn':turn}
        self.active[name]=copy.deepcopy(result);self.active_keys[name]=key
        return key

    def manifest(self,case):
        return [{'tool':entry['tool'],'key':key,'source_turn':entry['source_turn'],'args':entry['args']}
                for key,entry in self.entries.items() if self.key(entry['tool'],entry['args'],case)==key]

    def restore(self,case):
        restored=[]
        for item in self.manifest(case):
            name=item['tool'];key=item['key']
            if self.active_keys.get(name)==key:continue
            self.active[name]=copy.deepcopy(self.entries[key]['result']);self.active_keys[name]=key;restored.append(name)
        return {'restored':restored,'observations':copy.deepcopy(self.active),'evidence_keys':copy.deepcopy(self.active_keys)}

def public_kind(text):
    # Transparent limited-domain routing of PUBLIC question wording, never ids/gold.
    patterns=[('security',r'注入|injection'),('valid',r'有效|合法|異常資料|validity'),
              ('group',r'群組|共同|聯合|joint'),('sensitivity',r'敏感|擾動|sensitivity'),
              ('gap',r'差距|分歧|gap'),('issues',r'問題代碼|風險代碼|issues'),
              ('decision',r'轉介|決策|referral|decision'),('probability',r'機率|probability')]
    found=[kind for kind,pattern in patterns if re.search(pattern,text,re.I)]
    return found[0] if len(found)==1 else None

def dependency_plan(questions,observations):
    routing={q['id']:public_kind(q['text']) for q in questions}
    unsafe=(not observations.get('validate',{}).get('valid',True) or observations.get('security',{}).get('injection_suspected',False))
    p=observations.get('predict',{})
    correlated=p.get('recent_utilization',0)>.8 and p.get('training_mean_bill_correlation',0)>.8
    required={'validate','security'}
    for kind in routing.values():
        if unsafe:continue
        if kind in ('issues','decision'):required.update(['predict','compare','sensitivity']);required.update(['group_test'] if correlated else [])
        elif kind in ('probability','gap','sensitivity','group'):
            required.add({'probability':'predict','gap':'compare','sensitivity':'sensitivity','group':'group_test'}[kind])
    order=[n for n in TOOLS if n in required]
    return {'routing_hint':routing,'required':order,'missing':[n for n in order if n not in observations],
            'conditional':'After predict, if utilization>.8 and training bill correlation>.8 add bills group test for policy answers.',
            'unsafe':unsafe,'ambiguous_ids':[qid for qid,kind in routing.items() if kind is None]}
