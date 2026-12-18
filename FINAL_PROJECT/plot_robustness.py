"""Publication figures from the completed question-coverage extension."""
import csv
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

OUT=Path(__file__).resolve().parent/'outputs/robustness_20261217'
ORDER=['paraphrase','multi_question','multi_turn','compound']
LABELS=['不同問法\n3人、9任務','一次多題\n3人、3任務','三輪追問\n3人、3對話','未見複合異常\n3人、3任務']


def main():
    with (OUT/'family_summary.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
    plt.rcParams.update({'font.sans-serif':['Microsoft JhengHei','DejaVu Sans'],'axes.unicode_minus':False,'font.size':10})
    fig,axes=plt.subplots(1,2,figsize=(11,4.8),constrained_layout=True);x=np.arange(4)
    for ax,key,title in [(axes[0],'question_completion_rate','嚴格逐題完成率'),(axes[1],'omission_rate','遺漏率（無非空對應答案）')]:
        for i,(mode,name,color) in enumerate([('react','ReAct','#CD7A20'),('creditguard','CreditGuard','#168F84')]):
            vs=[float(next(r for r in rows if r['mode']==mode and r['family']==k)[key])*100 for k in ORDER]
            bars=ax.bar(x+(i-.5)*.34,vs,.34,color=color,label=name)
            for bar,v in zip(bars,vs):ax.text(bar.get_x()+bar.get_width()/2,v+1.4,f'{v:.1f}%',ha='center',fontsize=8)
        ax.set_xticks(x,LABELS,fontsize=8);ax.set_ylim(0,115);ax.set_title(title);ax.set_ylabel('%');ax.spines[['top','right']].set_visible(False)
    axes[0].legend(loc='upper left',ncol=2)
    fig.suptitle('12名新客戶的探索性補測，共18組配對任務、36次執行\n改寫不是獨立新客戶，三輪對話共用原預算上限',fontsize=12)
    fig.savefig(OUT/'question_coverage.png',dpi=220);fig.savefig(OUT/'question_coverage.svg');plt.close(fig)
    with (OUT/'equal_family_macro.csv').open(encoding='utf-8-sig') as f:macro={r['mode']:r for r in csv.DictReader(f)}
    fig,axes=plt.subplots(1,2,figsize=(9,3.5),constrained_layout=True)
    for ax,key,title in [(axes[0],'avg_tokens','四類等權平均回傳token／任務'),(axes[1],'avg_tools','四類等權平均工具／任務')]:
        vs=[float(macro[m][key]) for m in ('react','creditguard')]
        ax.bar(['ReAct','CreditGuard'],vs,color=['#CD7A20','#168F84'],width=.55)
        ax.set_title(title);ax.set_ylim(0,max(vs)*1.22 if max(vs) else 1);ax.spines[['top','right']].set_visible(False)
        for i,v in enumerate(vs):ax.text(i,v*1.025,f'{v:,.0f}' if key=='avg_tokens' else f'{v:.2f}',ha='center')
    fig.savefig(OUT/'question_cost.png',dpi=220);fig.savefig(OUT/'question_cost.svg');plt.close(fig)
    print('Question coverage and cost figures created.')


if __name__=='__main__':main()
