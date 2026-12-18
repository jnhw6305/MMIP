"""Create standalone research charts from frozen results (stdlib + matplotlib)."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs/react_port'


def main():
    with (OUT/'summary.csv').open(encoding='utf-8-sig') as handle:rows=list(csv.DictReader(handle))
    by={r['mode']:r for r in rows}
    modes=['fixed','react','creditguard_no_verifier','creditguard']
    labels=['Fixed rules','ReAct port','Domain only','CreditGuard']
    colors=['#64748b','#d97706','#3b82b6','#159a9c']
    fig,axes=plt.subplots(2,2,figsize=(11,7.5),constrained_layout=True)
    specs=[('analysis_accuracy','Complete analysis success rate','Percent',100),
           ('avg_tool_calls','Tool calls per case','Calls',1),
           ('avg_tokens','Reported tokens per case','Tokens',1),
           ('avg_active_seconds','Active time per case (excludes rate-limit wait)','Seconds',1)]
    for ax,(key,title,unit,scale) in zip(axes.flat,specs):
        values=[float(by[m][key])*scale for m in modes]
        bars=ax.bar(labels,values,color=colors,width=.62)
        ax.set_title(title,fontsize=11);ax.set_ylabel(unit)
        ax.spines[['top','right']].set_visible(False)
        ax.tick_params(axis='x',labelsize=9)
        ax.set_ylim(0,max(values)*1.2 if max(values) else 1)
        if key=='analysis_accuracy':ax.set_ylim(0,115)
        for bar,value in zip(bars,values):
            label=f'{value:.1f}%' if scale==100 else (f'{value:,.0f}' if key=='avg_tokens' else f'{value:.2f}')
            ax.annotate(label,(bar.get_x()+bar.get_width()/2,bar.get_height()),ha='center',va='bottom',fontsize=9,xytext=(0,3),textcoords='offset points')
    fig.suptitle('Source-pinned ReAct credit-task port: matched-model comparison\n15 fresh challenge cases per workflow, one execution per case',fontsize=13)
    fig.savefig(OUT/'react_comparison.png',dpi=220)
    fig.savefig(OUT/'react_comparison.svg')
    plt.close(fig)
    print('Created react_comparison.png and react_comparison.svg')


if __name__=='__main__':main()
