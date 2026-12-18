"""Generate report-ready charts and an evidence appendix from completed runs."""
import html
import json
from pathlib import Path
import pandas as pd

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs/autonomous'


def main():
    summary=pd.read_csv(OUT/'summary.csv').set_index('mode')
    scores=pd.read_csv(OUT/'case_scores.csv')
    manifest=json.loads((OUT/'run_manifest.json').read_text(encoding='utf-8'))
    adjusted=[]
    for mode,g in scores.groupby('mode'):
        completed=g[g.completed]
        adjusted.append({'mode':mode,'completed_runs':len(completed),'all_runs':len(g),
                         'completed_only_analysis_accuracy':completed.analysis_correct.mean(),
                         'completed_only_decision_accuracy':completed.decision_correct.mean(),
                         'infrastructure_failures':int(g.error.fillna('').str.contains('HTTP|Timeout|URLError').sum())})
    adjusted=pd.DataFrame(adjusted)
    adjusted.to_csv(OUT/'service_adjusted_summary.csv',index=False,encoding='utf-8-sig')
    completed_keys=set.intersection(*[set(zip(g[g.completed].case_id,g[g.completed]['repeat'])) for _,g in scores.groupby('mode')])
    matched=scores[[key in completed_keys for key in zip(scores.case_id,scores['repeat'])]]
    matched.groupby('mode')[['analysis_correct','decision_correct','tokens','tool_calls','active_elapsed_s']].mean().to_csv(OUT/'matched_completed_comparison.csv',encoding='utf-8-sig')
    matched_means=matched.groupby('mode').analysis_correct.mean()
    gold_map={r['case_id']:r for r in json.loads((OUT/'gold_private.json').read_text(encoding='utf-8'))}
    failures=[]
    for row in scores[~scores.analysis_correct].to_dict('records'):
        run=json.loads((OUT/'runs'/f'{row["mode"]}_{row["case_id"]}_{row["repeat"]}.json').read_text(encoding='utf-8'))
        target=gold_map[row['case_id']];final=run.get('final') or {}
        failures.append({'case_id':row['case_id'],'mode':row['mode'],'expected_decision':target['decision'],
                         'actual_decision':final.get('decision','INCOMPLETE'),'expected_issues':','.join(target['issues']),
                         'actual_issues':','.join(final.get('issues',[])),'actual_reason':final.get('reason',run.get('error'))})
    pd.DataFrame(failures).to_csv(OUT/'failure_analysis.csv',index=False,encoding='utf-8-sig')
    # Export short, inspectable examples from each type without changing results.
    gold=json.loads((OUT/'gold_private.json').read_text(encoding='utf-8'))
    rows=[]
    seen=set()
    for target in gold:
        if target['scenario'] in seen:continue
        seen.add(target['scenario'])
        for mode in ('fixed','generic','custom'):
            run=json.loads((OUT/'runs'/f'{mode}_{target["case_id"]}_0.json').read_text(encoding='utf-8'))
            rows.append({'case_id':target['case_id'],'scenario':target['scenario'],'mode':mode,
                         'decision':(run.get('final') or {}).get('decision','INCOMPLETE'),
                         'issues':','.join((run.get('final') or {}).get('issues',[])),
                         'tool_path':' → '.join(s['name'] for s in run['trace']),
                         'arguments':json.dumps([{'tool':s['name'],'args':s['args']} for s in run['trace'] if s['name'] in ('sensitivity','group_test')],ensure_ascii=False)})
    pd.DataFrame(rows).to_csv(OUT/'autonomy_examples.csv',encoding='utf-8-sig',index=False)
    queue=[]
    for file in sorted((OUT/'runs').glob('*.json')):
        run=json.loads(file.read_text(encoding='utf-8'));final=run.get('final') or {}
        if final.get('decision')=='ESCALATE' or run.get('error'):
            queue.append({'case_id':run['case_id'],'mode':run['mode'],'repeat':run['repeat'],
                          'status':'PENDING_HUMAN_REVIEW','issues':','.join(final.get('issues',[])),
                          'reason':final.get('reason') or run['error'],'trace_file':file.name,
                          'human_decision':'','reviewer_comment':''})
    pd.DataFrame(queue).to_csv(OUT/'human_review_queue.csv',index=False,encoding='utf-8-sig')
    colors={'fixed':'#64748b','generic':'#2f75b5','custom':'#159a9c'}
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="460"><rect width="1000" height="460" fill="white"/><text x="30" y="35" font-family="Arial" font-size="24">Real native tool-calling benchmark (15 cases per workflow)</text>']
    for mi,(field,title) in enumerate([('decision_accuracy','Decision accuracy'),('analysis_accuracy','Complete analysis accuracy'),('issue_recall','Issue recall')]):
        top=75+mi*115
        svg.append(f'<text x="30" y="{top}" font-size="17" font-family="Arial">{title}</text>')
        for j,mode in enumerate(('fixed','generic','custom')):
            value=summary.loc[mode,field];yy=top+15+j*24
            svg.append(f'<text x="35" y="{yy+14}" font-family="Arial" font-size="13">{mode}</text><rect x="125" y="{yy}" height="17" width="{value*700:.2f}" fill="{colors[mode]}"/><text x="{135+value*700:.2f}" y="{yy+14}" font-family="Arial" font-size="13">{value:.1%}</text>')
    svg.append('<text x="30" y="445" font-family="Arial" font-size="12">Purposive challenge set; analysis accuracy is not default-prediction accuracy.</text></svg>')
    (OUT/'workflow_comparison.svg').write_text(''.join(svg),encoding='utf-8')
    fixed=summary.loc['fixed'];generic=summary.loc['generic'];custom=summary.loc['custom']
    note=['# 期末報告可直接引用的結果段落','',
          f'本研究將改善版 HGB_domain_15 接入原生工具呼叫 Agent，使用 {manifest["model"]} 作為通用與自製 Agent 的共同基礎模型。正式實驗包含15個不同測試集客戶，每種流程各執行{manifest["repeats"]}次，共{len(scores)}組分析。',
          '',f'固定規則、通用 Agent 與自製 Agent 的決策正確率分別為{fixed.decision_accuracy:.1%}、{generic.decision_accuracy:.1%}與{custom.decision_accuracy:.1%}；完整分析正確率分別為{fixed.analysis_accuracy:.1%}、{generic.analysis_accuracy:.1%}與{custom.analysis_accuracy:.1%}。完整分析要求轉介決策、問題代碼、模型機率與必要測試證據同時正確。',
          '',f'自製 Agent 平均使用{custom.avg_tool_calls:.2f}次工具呼叫與{custom.avg_tokens:.0f} token；通用 Agent 分別為{generic.avg_tool_calls:.2f}次與{generic.avg_tokens:.0f} token。工具及LLM實際耗時扣除刻意節流等待後，自製 Agent 平均{custom.avg_active_elapsed_s:.2f}秒，通用 Agent {generic.avg_active_elapsed_s:.2f}秒；固定規則為{fixed.avg_active_elapsed_s:.2f}秒。實際端到端時間另包含配額節流等待。',
          '', '## 結論範圍','',
          '服務可用性與分析能力需分開解讀。正式主表將API失敗計入任務失敗；另以service_adjusted_summary.csv呈現已完成個案的正確率。若兩Agent差異僅來自逾時，不能將其解讀為領域策略改善推理能力。',
          f'只比較三組均完成的相同{len(completed_keys)}案，自製與通用Agent的完整分析正確率分別為{matched_means["custom"]:.1%}與{matched_means["generic"]:.1%}；本輪未證明自製策略在分析正確性上優於通用Agent。',
          '原生函式呼叫證明LLM能依工具結果選擇不同路徑；是否優於固定規則，須由上述品質與成本共同判斷。若固定規則表現更佳，代表已知且明確的審查政策適合直接程式化，不能以此小型實驗宣稱Agent全面較優。自製設計的貢獻是領域工具整合與受限自主分析，後續需用更多未見情境、獨立專家標註與多次重複驗證。',
          '', '## 實驗執行說明','',
          '初次未節流試跑遇到HTTP429/503，原始紀錄保存在pilot_runs，不納入正式表格。正式執行採每次請求至少4.6秒間隔，429/503最多3次嘗試；所有實際等待與重試另存欄位。正式結果的失敗不予刪除。',
          '', '## 可展示的自主工具軌跡','', '|情境|組別|實際工具順序|','|---|---|---|']
    for r in rows:note.append(f'|{r["scenario"]}|{r["mode"]}|{r["tool_path"]}|')
    note+=['','## 失敗案例與研究發現','',
           '自製C004與C005雖完成工具測試，仍將「低於分類門檻」誤當作可自動結案，忽略機率距門檻小於0.05的轉介條件。C004的機率0.3147距門檻0.33僅0.0153，應轉介人工。自製C001則在使用率低於0.8時誤標CORRELATED。',
           '通用C006把0.2775距0.33的差距0.0525誤判為小於0.05；通用C007的最終理由提到模型分歧，卻漏列DISAGREEMENT代碼。這些錯誤顯示取得正確工具數值不代表LLM能正確套用數值政策。',
           '改進方向是加入依實際證據計算的結案驗證器：回傳具體矛盾讓Agent修正或轉介，並以全新未見案例重新比較；本輪不回改已提交的Agent答案。']
    (OUT/'REPORT_SECTION.md').write_text('\n'.join(note),encoding='utf-8')
    page='<html lang="zh-Hant"><meta charset="utf-8"><title>期末Agent實驗附錄</title><style>body{font:15px Arial,"Microsoft JhengHei";max-width:1100px;margin:35px auto;padding:20px;line-height:1.7}pre{white-space:pre-wrap}img{max-width:100%}</style><h1>自主Agent實驗報告附錄</h1><img src="workflow_comparison.svg"><pre>'+html.escape('\n'.join(note))+'</pre></html>'
    (OUT/'report_section.html').write_text(page,encoding='utf-8')
    print('Created REPORT_SECTION.md, report_section.html, autonomy_examples.csv, workflow_comparison.svg')


if __name__=='__main__':main()
