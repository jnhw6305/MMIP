"""Prospective exact McNemar power, summing discordant-pair binomials."""
import csv
import json
import math
from functools import lru_cache
from pathlib import Path

OUT=Path(__file__).resolve().parent/'outputs/dependency_v4_20261217'

@lru_cache(maxsize=None)
def binomial(n,p):
    if p==0:return [1.]+[0.]*n
    if p==1:return [0.]*n+[1.]
    return [math.exp(math.lgamma(n+1)-math.lgamma(k+1)-math.lgamma(n-k+1)+k*math.log(p)+(n-k)*math.log1p(-p)) for k in range(n+1)]

@lru_cache(maxsize=None)
def exact_p(wins,losses):
    n=wins+losses
    return min(1.,2*sum(math.comb(n,k) for k in range(min(wins,losses)+1))/2**n) if n else 1.

def power(n,cg_only,react_only,alpha=.05):
    discord=cg_only+react_only
    if not discord:return 0.
    total=0.
    for d,pd in enumerate(binomial(n,discord)):
        total+=pd*sum(pk for k,pk in enumerate(binomial(d,cg_only/discord)) if exact_p(k,d-k)<=alpha)
    return total

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    assert not (OUT/'power_analysis.json').exists(),'Preserve prospective analysis'
    scenarios=[(.15,.05),(.20,.05),(.25,.05),(.10,.10)]
    rows=[];choices=[]
    for a,b in scenarios:
        found=None
        for n in range(6,301,6):
            value=power(n,a,b);rows.append({'n_pairs':n,'cg_only':a,'react_only':b,'difference':a-b,'exact_power':value})
            if value>=.8 and found is None:found=n
        choices.append({'cg_only':a,'react_only':b,'difference':a-b,'first_multiple_of_six_for_80pct':found})
    selected=next(v['first_multiple_of_six_for_80pct'] for v in choices if v['cg_only']==.20)
    result={'method':'Unconditional exact two-sided McNemar power: D~Bin(N,p10+p01); W|D~Bin(D,p10/(p10+p01)); sum rejection probabilities.',
      'alpha':.05,'target_power':.8,'planning_cg_only':.20,'planning_react_only':.05,'minimum_meaningful_difference':.15,
      'assumptions_are_not_pilot_estimates':True,'rationale':'15pp target under a dynamic-update challenge; no estimate of new paired discordance from static six-case compiler tie.',
      'chosen_pairs':selected,'chosen_power':power(selected,.20,.05),'scenarios':choices,
      'stopping':'Fixed selected N; no p-value peeking or enlargement based on interim significance; quota interruption preserves resumable partial results.',
      'sources':['https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html','https://www.stata.com/manuals/pss-2powerpairedproportions.pdf'],
      'scope':'Power depends on assumed paired discordance. Smaller or absent effects may be underpowered; no guaranteed significance.'}
    (OUT/'power_analysis.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    with (OUT/'power_curve.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
