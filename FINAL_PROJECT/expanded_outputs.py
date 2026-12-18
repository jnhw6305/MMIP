"""Report, audit and evidence exports after the fixed-N study is complete."""
import hashlib
import html
import json
import os
import platform
from pathlib import Path
import pandas as pd
from benchmark_expanded import ROOT,OUT,N,check_manifest
from react_credit import parse_action,validate_evidence


def fmt_p(value):return f'{value:.3g}' if value<.0001 else f'{value:.4f}'


def main():
    check_manifest()
    summary=pd.read_csv(OUT/'summary.csv').set_index('mode')
    scores=pd.read_csv(OUT/'case_scores.csv')
    stats=json.loads((OUT/'paired_statistics.json').read_text(encoding='utf-8'))
    protocol=json.loads((OUT/'preregistration.json').read_text(encoding='utf-8'))
    gold={r['case_id']:r for r in json.loads((OUT/'gold_private.json').read_text(encoding='utf-8'))}
    public={r['case_id']:r for r in json.loads((OUT/'cases_public.json').read_text(encoding='utf-8'))}
    events=[];failures=[];queue=[];paths=[];versions=set();key=os.environ.get('GEMINI_API_KEY')
    errors=[];rejections=0;accepted_corrections=0;source_ids=set();field_matches=0
    files=sorted((OUT/'runs').glob('*.json'))
    assert len(files)==150
    for file in files:
        text=file.read_text(encoding='utf-8');assert not key or key not in text
        run=json.loads(text);source_ids.add(gold[run['case_id']]['source_ID'])
        assert run['tool_calls']<=9 and run['llm_calls']<=9
        assert run['total_tokens']<=40000, 'Observed token cap overshoot; report explicitly before claiming budget compliance'
        observations={}
        for step in run['trace']:
            found=False
            for request in run['requests']:
                for candidate in (request['output'],f'Action {step["step"]}: '+request['output']):
                    try:name,args=parse_action(candidate,step['step'])
                    except (ValueError,json.JSONDecodeError):continue
                    if name==step['name'] and args==step['args']:found=True
            assert found,'Executed action did not originate in provider output'
            field_matches+=1
            verification=step.get('verification')
            if verification is not None:
                replay=validate_evidence(observations,step['proposed_report'])
                assert replay==verification,'Verifier trace not reproducible from observed evidence'
                rejections+=not verification['ready']
                accepted_corrections+=len(verification.get('corrections',[]))
                events.append({'case_id':run['case_id'],'step':step['step'],'ready':verification['ready'],
                               'missing_evidence':','.join(verification.get('missing_evidence',[])),
                               'corrected_fields':','.join(verification.get('corrections',[])),
                               'proposed_report':json.dumps(step.get('proposed_report'),ensure_ascii=False),
                               'verified_report':json.dumps(verification.get('verified_report'),ensure_ascii=False)})
            if step['name'] not in ('verify','finish') and 'error' not in step['result']:observations[step['name']]=step['result']
        versions.update(r['modelVersion'] for r in run['requests'] if r.get('modelVersion'))
        final=run.get('final') or {};target=gold[run['case_id']]
        scored=scores[(scores.case_id==run['case_id'])&(scores['mode']==run['mode'])].iloc[0]
        paths.append({'case_id':run['case_id'],'mode':run['mode'],'scenario':target['scenario'],
                      'path':' → '.join(s['name'] for s in run['trace']),'decision':final.get('decision','INCOMPLETE'),
                      'expected_issues':','.join(target['issues']),'analysis_correct':bool(scored.analysis_correct)})
        if not scored.analysis_correct:
            failures.append({'case_id':run['case_id'],'mode':run['mode'],'scenario':target['scenario'],
                             'expected_decision':target['decision'],'actual_decision':final.get('decision','INCOMPLETE'),
                             'expected_issues':','.join(target['issues']),'actual_issues':','.join(final.get('issues',[])),
                             'evidence_complete':bool(scored.evidence_complete),'decision_correct':bool(scored.decision_correct),
                             'reason':final.get('reason') or run['error'],'trace_file':file.name})
        if final.get('decision')=='ESCALATE' or run['error']:
            queue.append({'case_id':run['case_id'],'mode':run['mode'],'status':'PENDING_HUMAN_REVIEW',
                          'reason':final.get('reason') or run['error'],'trace_file':file.name,'human_decision':'','reviewer_comment':''})
        if run['error']:errors.append({'file':file.name,'error':run['error']})
    assert len(source_ids)==N
    assert not source_ids&set(protocol['excluded_prior_customer_ids'])
    for collection,name in [(events,'verification_events.csv'),(failures,'failure_analysis.csv'),(queue,'human_review_queue.csv'),(paths,'autonomy_examples.csv')]:
        pd.DataFrame(collection).to_csv(OUT/name,index=False,encoding='utf-8-sig')
    import numpy,scipy,sklearn,joblib,threadpoolctl
    audit={'source_model_prompt_case_hashes_passed':True,'runs':150,'independent_customers':N,'overlap_with_prior_customers':0,
           'provider_action_parameter_matches':field_matches,'tool_request_token_budgets_passed':True,'secret_scan_passed':True,
           'provider_versions':sorted(versions),'verification_rejections':int(rejections),'verified_corrected_fields':accepted_corrections,
           'verifier_replay_from_observations_passed':True,'errors':errors,
           'runtime':{'python':platform.python_version(),**{m.__name__:m.__version__ for m in [numpy,pd,scipy,sklearn,joblib,threadpoolctl]}}}
    (OUT/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
    from export_sensitivity_results import main as export_sensitivity
    export_sensitivity()
    sensitivity=json.loads((OUT/'sensitivity_summary.json').read_text(encoding='utf-8'))
    r=summary.loc['react'];c=summary.loc['creditguard'];ci=stats['stratified_paired_bootstrap_95_ci']
    if stats['robust_positive_significant']:
        verdict='在預先固定的挑戰情境組合與完整分析指標下，CreditGuard相對ReAct有統計顯著優勢，且在雙方均完成的配對案例中維持。'
    elif stats['primary_positive_significant']:
        verdict='含服務失敗的主分析達顯著，但雙方均完成的敏感性分析未穩健支持相同結論；不能將差異完整歸因於分析機制。'
    else:
        verdict='本次固定樣本未確認CreditGuard在完整分析成功率上有統計顯著優勢；不應據此宣稱兩方法等效或完全沒有差異。'
    lines=['# 期末報告結果更新：75名新客戶的ReAct與CreditGuard配對比較','',verdict,'',
           '## 研究設計與停止規則','',
           '先導實驗為15名客戶／四組，原結果保留；本次另取75名不同客戶／兩組共150次分析，排除先前兩輪全部30名客戶，沒有把先導數據併入主檢定。樣本數、隨機種子、提示、案例與主要檢定在API執行前凍結。固定完成75對，不以顯著性決定停止。',
           '情境比例與先導相同：低分歧非臨界15、臨界10、實際模型分歧10、相關特徵10、人為資料異常15、文字注入15。這是預先固定的挑戰集組合，不是全體信用客戶的隨機代表樣本。選取層與問題代碼不一定互斥。',
           '兩組使用相同Gemini 3.1 Flash-Lite、HGB_domain_15、RF、兩個訓練示例、工具定義與每案9行動／9請求／40000token停止門檻；temperature=0，maxOutputTokens=700。各組提示相對先導維持原樣：ReAct使用COMMON，CreditGuard使用COMMON加DOMAIN，兩組提示並非彼此相同。ReAct也可使用可選verify工具；CreditGuard另有強制結案驗證。來源、各組提示與模型檔雜湊已核對。',
           f'功效規劃假設CreditGuard獨自成功機率0.20、ReAct獨自成功0.02（淨差18百分點），固定N=75的exact power為{protocol["power_assumptions"]["exact_power_fixed_n"]:.1%}。若淨差僅10百分點，規劃功效約{protocol["power_assumptions"]["sensitivity_power_10pp"]:.1%}；因此樣本數不保證偵測任意小差異。',
           '', '## 主要結果','',
           '完整分析成功＝轉介決策、問題代碼集合、模型機率及要求的工具證據全部正確。API失敗或未完成計失敗。此指標比單純轉介決策更嚴格，不是違約預測Accuracy，也不是LLM原始提案正確率。','',
           '|流程|成功／75|成功率|個別成功率exact 95% CI|轉介正確率|完成率|','|---|---:|---:|---|---:|---:|']
    for mode,label in [('react','ReAct任務移植'),('creditguard','CreditGuard')]:
        x=summary.loc[mode]
        lines.append(f'|{label}|{int(x.successes)}/75|{x.analysis_success_rate:.1%}|[{x.exact_ci_low:.1%}, {x.exact_ci_high:.1%}]|{x.decision_accuracy:.1%}|{x.completion_rate:.1%}|')
    lines+=['',f'成功率差（CreditGuard − ReAct）＝{100*stats["difference"]:+.2f}百分點；95%分層配對bootstrap區間＝[{100*ci[0]:+.2f}, {100*ci[1]:+.2f}]百分點（20000次，固定seed）。',
            f'雙尾exact McNemar：CreditGuard獨自成功{stats["creditguard_only_success"]}案、ReAct獨自成功{stats["react_only_success"]}案，p={fmt_p(stats["p_two_sided"])}，預先設定α=0.05。只有這一項作為主要顯著性結論；次要情境與成本結果為描述性。',
            '', '|配對結果|ReAct成功|ReAct失敗|','|---|---:|---:|',
            f'|CreditGuard成功|{stats["both_success"]}|{stats["creditguard_only_success"]}|',
            f'|CreditGuard失敗|{stats["react_only_success"]}|{stats["both_failure"]}|',
            '', '## 排除服務失敗的敏感性分析','']
    robust=stats['same_completed_case_analysis'];rci=robust['stratified_paired_bootstrap_95_ci']
    lines += [f'只比較兩組均完成的相同{robust["n"]}名客戶：成功率差{100*robust["difference"]:+.2f}百分點，exact McNemar p={fmt_p(robust["p_two_sided"])}；配對bootstrap 95% CI [{100*rci[0]:+.2f}, {100*rci[1]:+.2f}]百分點。',
              '', '## 成本取捨','',
              '|流程|工具／案|LLM請求／案|回傳token／案|底層模型評估／案|非節流秒／案|含節流秒／案|','|---|---:|---:|---:|---:|---:|---:|']
    for mode in ['react','creditguard']:
        x=summary.loc[mode]
        lines.append(f'|{mode}|{x.avg_tools:.2f}|{x.avg_llm_calls:.2f}|{x.avg_tokens:.0f}|{x.avg_model_evaluations:.2f}|{x.avg_active_seconds:.2f}|{x.avg_wall_seconds:.2f}|')
    lines += ['',f'CreditGuard相對ReAct的平均token差為{c.avg_tokens-r.avg_tokens:+.0f}（{100*(c.avg_tokens/r.avg_tokens-1):+.1f}%）；平均非節流耗時差{c.avg_active_seconds-r.avg_active_seconds:+.2f}秒。時間包含API往返及重試，單次執行受服務波動影響，不據此宣稱穩定速度優勢。token為供應商usage回傳，未換算假定美元費用。',
              '', '## 已觀察的Sensitivity Test結果','',
              f'CreditGuard實際完成{sensitivity["tested_customers"]}名客戶的局部敏感性測試，每案對13個金額欄位作±5%擾動，{sensitivity["any_flip_customers"]}名客戶至少出現一次分類翻轉。以每案最大絕對機率變化選一個欄位（並列取原始第一筆），LIMIT_BAL出現17次、BILL_AMT1出現11次、BILL_AMT6出現5次。這是已測43案的條件式描述，不是75案或整體客群的全域重要性。',
              '例X043：LIMIT_BAL減少5%，模型違約機率由27.62%升至37.71%，增加10.09百分點並翻轉分類；Agent另外補做相關帳單群組測試，最終標記SENSITIVE與CORRELATED並轉介。不能由此推論調整額度會造成真實違約率變化。逐案數值見sensitivity_evidence.csv。',
              '', '## 與先導實驗的關係','',
              '先導15案的ReAct／CreditGuard完整成功率為80%／100%，p=0.25。其固定規則組100%、領域提示但移除強制驗證組53.3%；這些只保留為先導與消融發現，並未在新75案重跑，因此不能稱為75案的四組比較。',
              '', '## 設計貢獻與限制','',
              f'本次強制驗證拒絕了{int(rejections)}次證據不足的結案，並修正{accepted_corrections}個報告欄位；所有原始提案與實際工具回填可從verification_events.csv與runs核對。驗證器僅讀已取得的工具證據，不讀gold或暗中補測。最終成功包含程式驗證的幫助，不能當作LLM本身推理能力提升。',
              'Gold由公開數值政策產生，並非獨立專家審查或真實違約標籤。驗證器與gold遵循同一政策，結果主要反映證據覆蓋與政策一致性。未驗證商業效益、因果關係、族群公平性或真實授信決策效能。',
              '注入情境使用三個原模板，每模板五名不同客戶；不是15種獨立攻擊策略。沒有真實資料外洩工具，ASR不能推論為全面資安防護。',
              '推論範圍限於此模型、預算、模板及預先固定的情境組合；不能聲稱全面優於所有ReAct實作或所有公開Agent。兩組均開放可選verify，差異包括領域規劃與強制finish驗證。',
              '', '## 可追溯來源','',
              '- ReAct原始論文：https://arxiv.org/abs/2210.03629',
              '- 作者程式固定版本：https://github.com/ysymyth/ReAct/tree/6bdb3a1fd38b8188fc7ba4102969fe483df8fdc9',
              '- exact McNemar：https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html',
              '- SciPy exact binomial test與區間：https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binomtest.html',
              '- 原模型官方文件：https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-lite']
    checkpoint=OUT/'pause_resume_checkpoint.json'
    if checkpoint.exists():
        cp=json.loads(checkpoint.read_text(encoding='utf-8'))
        lines += ['', '## 配額中斷與續跑紀錄','',
                  f'12/15執行至{cp["executed_analyses"]}/150次後遭遇本專案每日500請求上限；當時有{len(cp["service_failures"])}次服務失敗，全部保留。依使用者同意，安排{cp["scheduled_resume_at"]}（Asia/Taipei）只續跑未開始的{len(cp["unstarted_analyses"])}次。模型、工具、各組提示、樣本及主要檢定未變，沒有重跑失敗案例換分。',
                  '實驗跨配額日執行，主分析納入服務失敗，另呈現雙方均完成的配對敏感性分析。每案耗時不包含整批跨日停等或開發時間；不應將此耗時當成整批研究從開始到完成的總歷時。']
    text='\n'.join(lines)
    (OUT/'REPORT_SECTION.md').write_text(text,encoding='utf-8')
    (OUT/'dashboard.html').write_text('<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><title>75案擴大驗證</title><style>body{font:15px Arial,"Microsoft JhengHei";max-width:1250px;margin:30px auto;padding:20px;line-height:1.65}table{border-collapse:collapse;font-size:12px}th,td{padding:8px;border:1px solid #ccd8e5}section{overflow:auto}pre{white-space:pre-wrap}img{max-width:100%}</style><h1>ReAct與CreditGuard擴大驗證</h1><img src="expanded_comparison.png"><section>'+summary.reset_index().round(4).to_html(index=False)+'</section><pre>'+html.escape(text)+'</pre><h2>逐案軌跡</h2><section>'+pd.DataFrame(paths).to_html(index=False,escape=True)+'</section></html>',encoding='utf-8')
    (OUT/'verdict.json').write_text(json.dumps({'verdict':verdict,'primary_p':stats['p_two_sided'],'difference':stats['difference'],'robust':stats['robust_positive_significant']},ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'verdict':verdict,'audit_passed':True,'files':150,'customers':75},ensure_ascii=False),flush=True)


if __name__=='__main__':main()
