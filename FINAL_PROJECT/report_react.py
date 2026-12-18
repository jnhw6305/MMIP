"""Build a teacher-facing evidence appendix without rerunning or editing trials."""
import html
import json
from pathlib import Path
import pandas as pd
from benchmark_react import COMMIT,MODES

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs/react_port'


def main():
    summary=pd.read_csv(OUT/'summary.csv').set_index('mode')
    scores=pd.read_csv(OUT/'case_scores.csv')
    gold={r['case_id']:r for r in json.loads((OUT/'gold_private.json').read_text(encoding='utf-8'))}
    paired=json.loads((OUT/'paired_statistics.json').read_text(encoding='utf-8'))
    provenance=json.loads((OUT/'source_provenance.json').read_text(encoding='utf-8'))
    evidence=[];queue=[];failures=[];events=[];referrals=[]
    for mode in MODES:
        for case_id,target in gold.items():
            file=OUT/'runs'/f'{mode}_{case_id}.json';run=json.loads(file.read_text(encoding='utf-8'))
            final=run.get('final') or {}
            row=scores[(scores['mode']==mode)&(scores.case_id==case_id)].iloc[0]
            evidence.append({'case_id':case_id,'mode':mode,'selection_stratum':target['scenario'],
                             'gold_issues':','.join(target['issues']), 'tool_path':' → '.join(s['name'] for s in run['trace']),
                             'decision':final.get('decision','INCOMPLETE'),'analysis_correct':bool(row.analysis_correct)})
            referrals.append({'mode':mode,'expected':target['decision'],'actual':final.get('decision','INCOMPLETE')})
            if final.get('decision')=='ESCALATE' or run['error']:
                queue.append({'case_id':case_id,'mode':mode,'status':'PENDING_HUMAN_REVIEW','issues':','.join(final.get('issues',[])),
                              'reason':final.get('reason') or run['error'],'trace_file':file.name,'human_decision':'','reviewer_comment':''})
            if not row.analysis_correct:
                failures.append({'case_id':case_id,'mode':mode,'expected_decision':target['decision'],'actual_decision':final.get('decision','INCOMPLETE'),
                                 'expected_issues':','.join(target['issues']),'actual_issues':','.join(final.get('issues',[])),
                                 'reason':final.get('reason') or run['error']})
            for step in run['trace']:
                verify=step.get('verification')
                if verify is not None:
                    events.append({'case_id':case_id,'step':step['step'],'ready':verify['ready'],
                                   'corrections':','.join(verify.get('corrections',[])),
                                   'missing_evidence':','.join(verify.get('missing_evidence',[])),
                                   'proposed_report':json.dumps(step['proposed_report'],ensure_ascii=False),
                                   'verified_report':json.dumps(verify.get('verified_report'),ensure_ascii=False)})
    pd.DataFrame(evidence).to_csv(OUT/'autonomy_examples.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame(queue).to_csv(OUT/'human_review_queue.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame(failures).to_csv(OUT/'failure_analysis.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame(events).to_csv(OUT/'verification_events.csv',index=False,encoding='utf-8-sig')
    escalation=[]
    for mode in MODES:
        rs=[r for r in referrals if r['mode']==mode]
        escalation.append({'mode':mode,
                           'correct_referrals':sum(r['expected']=='ESCALATE' and r['actual']=='ESCALATE' for r in rs),
                           'unnecessary_referrals':sum(r['expected']=='AUTO' and r['actual']=='ESCALATE' for r in rs),
                           'missed_referrals':sum(r['expected']=='ESCALATE' and r['actual']=='AUTO' for r in rs),
                           'correct_auto':sum(r['expected']=='AUTO' and r['actual']=='AUTO' for r in rs),
                           'incomplete':sum(r['actual']=='INCOMPLETE' for r in rs)})
    pd.DataFrame(escalation).to_csv(OUT/'human_referral_metrics.csv',index=False,encoding='utf-8-sig')
    c=summary.loc['creditguard'];r=summary.loc['react'];a=summary.loc['creditguard_no_verifier'];f=summary.loc['fixed']
    advantage=pd.DataFrame([{'comparison':'CreditGuard minus ReAct','accuracy_difference_pp':100*(c.analysis_accuracy-r.analysis_accuracy),
                             'tool_calls_difference':c.avg_tool_calls-r.avg_tool_calls,'tokens_difference':c.avg_tokens-r.avg_tokens,
                             'active_seconds_difference':c.avg_active_seconds-r.avg_active_seconds},
                            {'comparison':'Mandatory verifier minus domain-only','accuracy_difference_pp':100*(c.analysis_accuracy-a.analysis_accuracy),
                             'tool_calls_difference':c.avg_tool_calls-a.avg_tool_calls,'tokens_difference':c.avg_tokens-a.avg_tokens,
                             'active_seconds_difference':c.avg_active_seconds-a.avg_active_seconds}])
    advantage.to_csv(OUT/'contribution_comparison.csv',index=False,encoding='utf-8-sig')
    lines=['# 期末報告實驗章：可追溯ReAct基準與CreditGuard','',
           '## 研究目的','',
           '檢驗信用風險專用工具規劃與結案數值驗證，能否在相同模型、工具及預算下，改善公開ReAct方法移植到信用風險任務後的分析完整性。違約預測器固定，不以此實驗宣稱分類Accuracy提高。',
           '', '## 公開基準與版本','',
           '原始文獻：Yao et al. (2023), ReAct: Synergizing Reasoning and Acting in Language Models, ICLR 2023. https://arxiv.org/abs/2210.03629',
           f'公開程式：https://github.com/ysymyth/ReAct/blob/{COMMIT}/hotpotqa.ipynb 。本專案保留其逐步Thought–Action–Observation、單行動、真實觀察回填及解析失敗修復；移植至信用工具與Gemini。這是方法重現與任務移植，不是原論文原模型原任務分數重現。',
           '', '## 公平比較與個人設計','',
           '15個與上一輪Agent案例不重疊的客戶，每組每案一次，共60組。兩個格式示例取自訓練資料。案例選取條件為低分歧非臨界3、臨界2、模型分歧2、高使用率相關特徵2、人為資料異常3、文字注入3；這些是選取層，不保證問題代碼互斥，例如低分歧個案仍可能需要相關群組分析。',
           '三個LLM組使用同一Gemini 3.1 Flash-Lite、同一ReAct文字迴圈與工具清單、temperature=0、9次行動／9次生成請求／40000token預算。可選verify工具對所有LLM組開放。',
           '個人貢獻分為領域工具規劃與強制結案證據驗證：no_verifier移除的是強制finish驗證鉤子，仍保留共同可選verify工具；完整CreditGuard在證據不足時要求補測，證據完整時編譯正確數值結論。它不讀取gold、不暗中補跑工具；LLM原始提案及所有修正另存檔案。',
           '', '## 實測結果','',
           '完整分析成功定義為：轉介決策、問題代碼集合、模型機率及要求的工具證據全部正確。這比只要作出正確轉介更嚴格；在已知需要轉介後提早停止，可能決策正確而完整分析不成功。',
           '', '|流程|完整分析正確率|決策正確率|平均工具|平均token|非節流耗時秒|',
           '|---|---:|---:|---:|---:|---:|']
    for mode in MODES:
        x=summary.loc[mode]
        lines.append(f'|{mode}|{x.analysis_accuracy:.1%}|{x.decision_accuracy:.1%}|{x.avg_tool_calls:.2f}|{x.avg_tokens:.0f}|{x.avg_active_seconds:.2f}|')
    delta=100*(c.analysis_accuracy-r.analysis_accuracy)
    lines+=['',f'本次CreditGuard相對ReAct的完整分析正確率差異為{delta:+.2f}個百分點；相對移除強制驗證的領域Agent，差異為{100*(c.analysis_accuracy-a.analysis_accuracy):+.2f}個百分點。',
            f'代價：相對ReAct，平均增加{c.avg_tool_calls-r.avg_tool_calls:.2f}次工具、{c.avg_tokens-r.avg_tokens:.0f} token（{100*(c.avg_tokens/r.avg_tokens-1):.1f}%）與{c.avg_active_seconds-r.avg_active_seconds:.2f}秒非節流耗時。沒有觀察到速度優勢。',
            f'配對檢定：CreditGuard獨自正確{paired["custom_only_correct"]}案、ReAct獨自正確{paired["react_only_correct"]}案，exact McNemar p={paired["exact_paired_mcnemar_p"]:.4f}。']
    if paired['exact_paired_mcnemar_p']>=.05:
        lines+=['此小樣本未達0.05顯著門檻；可描述本次觀察到的差異，不可聲稱已統計證明全面優於ReAct。']
    lines+=['', '## 驗證器如何影響自主行動','',
            '驗證器拒絕缺少測試證據的finish後，Agent仍需自行產生後續Action；這可從runs中的連續Observation與Action核對。正式逐案工具順序見autonomy_examples.csv，原始提案與修正見verification_events.csv。',
            '具體案例：ReAct在R006及R007已正確轉介，但未完成敏感性測試；R009已正確標記相關特徵，卻缺少群組測試。完整CreditGuard補齊這些證據。R004則由驗證器將原始AUTO提案修正為ESCALATE：機率0.3727與門檻0.33相差0.0427，小於0.05。',
            '因此，本輪對ReAct的優勢是預先定義的分析完整性，不是轉介決策正確率；兩者轉介決策均為100%。僅加入領域規劃的消融組為53.3%，顯示不可將全部效益歸因於提示增加。',
            '', '## 實驗限制','',
            '本次為15名目的性挑戰案例、每案一次，gold由公開數值政策產生，尚無獨立專家標註或外部資料驗證。強制驗證直接提升最終報告可靠性，不能將其歸因為LLM推理能力提升。固定規則的結果也必須保留；若固定規則較快且正確，代表這批明確政策可直接程式化。',
            'API失敗計為失敗，另提供相同已完成案例比較。時間含工具與API往返，刻意節流等待另列；token為實際usage，不等於已確認的美元費用。注入是三來源文字模擬，沒有真實資料外洩工具。',
            '', '## 重現證據','',
            'source_provenance.json、protocol.json、run_manifest.json、audit.json與全部60份runs紀錄提供來源、提示、版本、工具參數、實際觀察、程式雜湊及驗證修正。']
    text='\n'.join(lines)
    (OUT/'REPORT_SECTION.md').write_text(text,encoding='utf-8')
    page='<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><title>ReAct重現實驗章</title><style>body{font:15px Arial,"Microsoft JhengHei";max-width:1150px;margin:35px auto;padding:20px;line-height:1.7}pre{white-space:pre-wrap}img{max-width:100%}</style><h1>ReAct重現與CreditGuard比較</h1><img src="react_comparison.png"><pre>'+html.escape(text)+'</pre></html>'
    (OUT/'report_section.html').write_text(page,encoding='utf-8')
    print('Created report section, verification events, failures, review queue and contribution comparison.')


if __name__=='__main__':main()
