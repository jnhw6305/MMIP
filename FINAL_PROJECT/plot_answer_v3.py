"""Scientific figures keep initial and compact cohorts separate."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs/answer_v3_20261217'
COMPACT=ROOT/'outputs/answer_v3_compact_20261217'

def rows(folder,name):
    with (folder/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))

def main():
    plt.rcParams.update({'font.sans-serif':['Microsoft JhengHei','DejaVu Sans'],'axes.unicode_minus':False,'font.size':9})
    arms=['react','creditguard_v3','creditguard_v3_raw','react_same_compiler']
    labels=['ReAct\n原始回覆','CreditGuard\n編譯交付','CreditGuard\n編譯前提案','ReAct\n同編譯控制']
    colors=['#CD7A20','#168F84','#89979F','#79ACBD']
    fig,axes=plt.subplots(1,2,figsize=(11,4.3),constrained_layout=True)
    for ax,folder,title in [(axes[0],OUT,'初版v3：12名新客戶、每組84題'),(axes[1],COMPACT,'精簡v3.1：另6名新客戶、每組42題')]:
        summary={r['arm']:r for r in rows(folder,'summary.csv')};values=[float(summary[a]['equal_customer_strict'])*100 for a in arms]
        ax.bar(range(4),values,color=colors,width=.65);ax.set_xticks(range(4),labels,fontsize=8)
        ax.set_ylim(0,115);ax.set_ylabel('每客戶等權嚴格完成率（%）');ax.set_title(title);ax.spines[['top','right']].set_visible(False)
        for i,value in enumerate(values):ax.text(i,value+2,f'{value:.1f}%',ha='center')
    fig.savefig(OUT/'answer_quality.png',dpi=220);fig.savefig(OUT/'answer_quality.svg');plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(11,4.3),sharey=True)
    fig.subplots_adjust(top=.80,bottom=.22,wspace=.12,left=.08,right=.98)
    for ax,folder,title in [(axes[0],OUT,'初版v3：12名新客戶'),(axes[1],COMPACT,'精簡v3.1：另6名新客戶')]:
        data=rows(folder,'episode_scores.csv');ids=sorted({r['episode_id'] for r in data});x=np.arange(len(ids))
        for mode,name,color,offset in [('react','ReAct','#CD7A20',-.12),('creditguard_v3','CreditGuard','#168F84',.12)]:
            values=[int(next(r for r in data if r['arm']==mode and r['episode_id']==eid)['tokens']) for eid in ids]
            ax.scatter(x+offset,values,s=27,c=color,label=name)
        ax.axhline(40000,color='#B64C4D',linestyle='--',linewidth=1,label='40,000停止門檻')
        ax.set_xticks(x,[s.split('_')[0] for s in ids],rotation=45,fontsize=8);ax.set_ylim(15000,44500)
        ax.set_title(title);ax.spines[['top','right']].set_visible(False)
    handles,labels=axes[0].get_legend_handles_labels()
    fig.legend(handles,labels,loc='upper center',bbox_to_anchor=(.5,.99),ncol=3,fontsize=9)
    axes[0].set_ylabel('每段三輪對話實際回傳token')
    fig.savefig(OUT/'token_by_dialogue.png',dpi=220);fig.savefig(OUT/'token_by_dialogue.svg');plt.close(fig)
    print('Separated quality and per-dialogue token figures generated.')

if __name__=='__main__':main()
