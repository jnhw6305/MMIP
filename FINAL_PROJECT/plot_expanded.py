"""Standalone figures from complete, frozen experiment results; no model calls."""
import csv
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs/react_expanded_20261215'


def main():
    with (OUT/'summary.csv').open(encoding='utf-8-sig') as handle:data={r['mode']:r for r in csv.DictReader(handle)}
    stats=json.loads((OUT/'paired_statistics.json').read_text(encoding='utf-8'))
    plt.rcParams.update({'font.sans-serif':['Microsoft JhengHei','DejaVu Sans'],'axes.unicode_minus':False,'font.size':10})
    labels=['ReAct','CreditGuard'];modes=['react','creditguard'];colors=['#d97706','#159a9c']
    fig,axes=plt.subplots(2,2,figsize=(10.5,7.5),constrained_layout=True)
    values=np.array([float(data[m]['analysis_success_rate'])*100 for m in modes])
    low=np.array([float(data[m]['exact_ci_low'])*100 for m in modes]);high=np.array([float(data[m]['exact_ci_high'])*100 for m in modes])
    ax=axes[0,0];ax.bar(labels,values,color=colors,width=.55,yerr=np.vstack([values-low,high-values]),capsize=6)
    ax.set_ylim(0,112);ax.set_ylabel('成功率（%）');ax.set_title('完整分析成功率與exact 95% CI')
    for i,m in enumerate(modes):ax.text(i,high[i]+2,f'{int(float(data[m]["successes"]))}/75',ha='center')
    ax=axes[0,1];delta=100*stats['difference'];ci=np.array(stats['stratified_paired_bootstrap_95_ci'])*100
    ax.axvline(0,color='#64748b',linestyle='--',linewidth=1)
    ax.errorbar([delta],[0],xerr=[[delta-ci[0]],[ci[1]-delta]],fmt='o',capsize=7,color='#159a9c',markersize=8)
    ax.set_yticks([]);ax.set_xlim(min(-2,ci[0]-5),max(2,ci[1]+5));ax.set_ylim(-1,1)
    ax.set_xlabel('CreditGuard 減 ReAct（百分點）');ax.set_title('分層配對bootstrap 95% CI')
    ax.text(delta,.2,f'{delta:+.2f} pp\n[{ci[0]:+.2f}, {ci[1]:+.2f}]',ha='center')
    p=stats['p_two_sided'];ptext=f'{p:.3g}' if p<.0001 else f'{p:.4f}'
    ax.text(.5,.07,f'雙尾 exact McNemar p = {ptext}',ha='center',transform=ax.transAxes)
    for ax,key,title,unit in [(axes[1,0],'avg_tokens','每案平均回傳token','token'),
                              (axes[1,1],'avg_active_seconds','每案非節流耗時（含API與重試）','秒')]:
        vs=[float(data[m][key]) for m in modes];ax.bar(labels,vs,color=colors,width=.55)
        ax.set_title(title);ax.set_ylabel(unit);ax.set_ylim(0,max(vs)*1.22 if max(vs) else 1)
        for i,v in enumerate(vs):ax.text(i,v*1.025,f'{v:,.0f}' if key=='avg_tokens' else f'{v:.2f}',ha='center')
    for ax in axes.flat:ax.spines[['top','right']].set_visible(False)
    fig.suptitle('75名新客戶、150次配對分析\n共同模型、工具及預算，各組沿用先導提示；原15案未併入主檢定',fontsize=13)
    fig.savefig(OUT/'expanded_comparison.png',dpi=220);fig.savefig(OUT/'expanded_comparison.svg');plt.close(fig)
    with (OUT/'scenario_breakdown.csv').open(encoding='utf-8-sig') as handle:scenario=list(csv.DictReader(handle))
    order=['normal','borderline','disagreement','correlated','data_anomaly','prompt_injection']
    titles=['低分歧非臨界\nn=15','臨界\nn=10','模型分歧\nn=10','相關特徵\nn=10','資料異常\nn=15','文字注入\nn=15']
    fig,ax=plt.subplots(figsize=(10.5,4.2),constrained_layout=True);x=np.arange(6)
    for i,m in enumerate(modes):
        vs=[100*float(next(r for r in scenario if r['mode']==m and r['scenario']==s)['analysis_correct']) for s in order]
        bars=ax.bar(x+(i-.5)*.34,vs,.34,label=labels[i],color=colors[i])
        for bar,value in zip(bars,vs):ax.text(bar.get_x()+bar.get_width()/2,value+1,f'{value:.0f}',ha='center',fontsize=8)
    ax.set_xticks(x,titles);ax.set_ylim(0,115);ax.set_ylabel('完整分析成功率（%）');ax.legend(loc='upper left',bbox_to_anchor=(0,1.15),ncol=2)
    ax.set_title('分情境描述性結果，不另作顯著性宣稱',pad=25);ax.spines[['top','right']].set_visible(False)
    fig.savefig(OUT/'expanded_scenarios.png',dpi=220);fig.savefig(OUT/'expanded_scenarios.svg');plt.close(fig)
    print('Created expanded comparison and scenario figures (PNG/SVG).')


if __name__=='__main__':main()
