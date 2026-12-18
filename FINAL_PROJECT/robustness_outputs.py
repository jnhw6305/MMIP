"""Audit and report the completed exploratory coverage study; no API calls."""
import collections
import json
import math
import os
from pathlib import Path
import pandas as pd
from benchmark_robustness import OUT, ROOT, check_manifest
from react_credit import parse_action, validate_evidence
from robustness_scoring import matches

FAMILIES = ['paraphrase','multi_question','multi_turn','compound']
NAMES = {'paraphrase':'不同問法','multi_question':'一次多題','multi_turn':'三輪追問','compound':'未見複合異常'}


def main():
    check_manifest()
    files = sorted((OUT/'runs').glob('*.json'))
    assert len(files) == 36
    protocol = json.loads((OUT/'preregistration.json').read_text(encoding='utf-8'))
    gold = {r['episode_id']:r for r in json.loads((OUT/'gold_private.json').read_text(encoding='utf-8'))}
    question = pd.read_csv(OUT/'question_scores.csv')
    episodes = pd.read_csv(OUT/'episode_scores.csv')
    family = pd.read_csv(OUT/'family_summary.csv')
    macro = pd.read_csv(OUT/'equal_family_macro.csv').set_index('mode')
    versions=set(); actions=0; rejections=0; preserved=0; errors=[]; budgets=[]
    details=[]; turns=[]
    key=os.environ.get('GEMINI_API_KEY','')
    for file in files:
        raw=file.read_text(encoding='utf-8'); assert not key or key not in raw
        run=json.loads(raw); g=gold[run['episode_id']]
        assert run['tool_calls']<=9 and run['llm_calls']<=9
        assert [s['step'] for s in run['trace']]==list(range(1,len(run['trace'])+1))
        assert len(run['turns'])==len(g['turns'])
        if run['total_tokens']>40000:budgets.append({'file':file.name,'tokens':run['total_tokens']})
        obs={}
        for step in run['trace']:
            found=False
            for request in run['requests']:
                for candidate in [request['output'],f'Action {step["step"]}: '+request['output']]:
                    try:name,args=parse_action(candidate,step['step'])
                    except (ValueError,json.JSONDecodeError):continue
                    if name==step['name'] and args==step['args']:found=True
            assert found;actions+=1
            if step.get('verification') is not None:
                replay=validate_evidence(obs,step['proposed_report']);assert replay==step['verification']
                if replay['ready']:
                    assert step['result'].get('answers')==step['proposed_report'].get('answers')
                    preserved+=1
                else:rejections+=1
            if step['name'] not in ('finish','verify') and 'error' not in step['result']:obs[step['name']]=step['result']
        versions.update(q['modelVersion'] for q in run['requests'] if q.get('modelVersion'))
        if run.get('error'):errors.append({'file':file.name,'error':run['error']})
        for turn, expected in zip(run['turns'],g['turns']):
            answers=(turn.get('final') or {}).get('answers',[])
            answers=answers if isinstance(answers,list) else []
            observed=turn['observations_at_end']; count_addressed=0; count_content=0
            for target in expected:
                found=[a for a in answers if isinstance(a,dict) and a.get('id')==target['id']]
                answer=found[0] if len(found)==1 else {}
                addressed=any(isinstance(a.get('value'),dict) and bool(a['value']) for a in found)
                content_ok=len(found)==1 and answer.get('status')==target['status'] and matches(answer.get('value'),target['value'])
                required=set(target['required_tools']); collected=required.issubset(observed)
                citations=answer.get('evidence',[]);citations=citations if isinstance(citations,list) else []
                citations_ok=required.issubset(citations) and set(citations).issubset(observed)
                normalized=dict(answer.get('value') or {}) if isinstance(answer.get('value'),dict) else {}
                format_note=''
                if target['kind']=='decision' and 'decision' not in normalized and 'referral' in normalized:
                    normalized['decision']=normalized['referral'];format_note='referral_alias_for_decision'
                if target['kind']=='group' and 'group' not in normalized and observed.get('group_test',{}).get('group')=='bills' and 'max_abs_change_pp' in normalized:
                    normalized['group']='bills';format_note='omitted_redundant_bills_label'
                semantic_ok=len(found)==1 and answer.get('status')==target['status'] and matches(normalized,target['value'])
                strict=question[(question.episode_id==run['episode_id'])&(question['mode']==run['mode'])&(question.turn==turn['turn'])&(question.question_id==target['id'])].iloc[0]
                details.append({'episode_id':run['episode_id'],'case_id':run['case_id'],'mode':run['mode'],'family':g['family'],
                                'turn':turn['turn'],'question_id':target['id'],'kind':target['kind'],
                                'addressed':addressed,'content_correct':content_ok,'required_tools_collected':collected,
                                'semantic_core_correct':semantic_ok,'format_note':format_note,
                                'complete_tool_citations':citations_ok,'strict_complete':bool(strict.correct),
                                'citation_only_failure':content_ok and collected and not citations_ok,
                                'missing_tools':','.join(sorted(required-set(observed))),
                                'expected_value':json.dumps(target['value'],ensure_ascii=False),
                                'actual_value':json.dumps(answer.get('value'),ensure_ascii=False),
                                'trace_file':file.name})
                count_addressed+=addressed;count_content+=content_ok
            turns.append({'episode_id':run['episode_id'],'case_id':run['case_id'],'mode':run['mode'],'family':g['family'],
                          'turn':turn['turn'],'requested':len(expected),'addressed':count_addressed,'content_correct':count_content,
                          'accepted_finish':turn['final'] is not None,'actions':turn['actions_this_turn'],'error':turn['error'] or ''})
    details=pd.DataFrame(details);turns=pd.DataFrame(turns)
    details.to_csv(OUT/'answer_diagnostics.csv',index=False,encoding='utf-8-sig')
    turns.to_csv(OUT/'turn_scores.csv',index=False,encoding='utf-8-sig')
    decomposed=details.groupby(['mode','family'])[['addressed','content_correct','semantic_core_correct','strict_complete','citation_only_failure']].mean().reset_index()
    decomposed.to_csv(OUT/'answer_decomposition.csv',index=False,encoding='utf-8-sig')
    consistency=[]
    for (mode,cid), group in episodes[episodes.family=='paraphrase'].groupby(['mode','case_id']):
        consistency.append({'mode':mode,'case_id':cid,'wordings':len(group),
                            'all_wordings_complete':bool(group.all_complete.all()),
                            'same_correct_question_count':group.correct.nunique()==1,
                            'min_correct_questions':int(group.correct.min()),'max_correct_questions':int(group.correct.max())})
    pd.DataFrame(consistency).to_csv(OUT/'paraphrase_consistency.csv',index=False,encoding='utf-8-sig')
    audit={'frozen_sources_inputs_models_passed':True,'executions':36,'paired_tasks':18,'independent_customers':12,
           'prior_customer_overlap':0,'provider_versions':sorted(versions),'provider_action_parameter_matches':actions,
           'actions_and_generation_request_caps_passed':True,'reported_token_threshold_overshoots':budgets,
           'verifier_replay_passed':True,'accepted_creditguard_answer_lists_preserved_unchanged':preserved,
           'rejected_core_finishes':rejections,'service_errors':errors,'secret_value_scan_passed':True,
           'question_counts_per_arm':{mode:int((question['mode']==mode).sum()) for mode in ('react','creditguard')},
           'answer_decomposition_status':'Supplementary descriptive diagnosis added after inspection of first run; original frozen strict scoring retained',
           'semantic_normalization_status':'Post-study descriptive check only: referral/decision alias and redundant group label. No raw answers or primary scores changed.',
           'no_new_question_coverage_guard':True,'future_turn_budget_reset':False}
    (OUT/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
    lines=['# 不同問法、多問題、多輪追問與未見複合異常補測','',
           '## 設計與評分範圍','',
           '探索性補測使用12名新客戶，排除先前全部105名Agent案例。不同問法為3人各3種中文改寫及題目順序；其餘三類各3人。每組18個任務、共36次執行，不把18個任務當作18名獨立客戶，也不併入原75案主檢定。',
           '兩組共用原Gemini 3.1 Flash-Lite、信用模型、工具計算、兩個原訓練示例及共同逐題JSON回覆介面，溫度0、單次輸出700token。每個單輪任務或整段三輪對話共用9行動、9生成請求、40000回傳token停止門檻，追問不重設預算。每類皆包含安全拒算情境；符合政策的明確blocked回答可算完成。',
           'CreditGuard沿用原核心證據驗證器，逐題answers由LLM產生並原樣保留，未加入問題覆蓋驗證器，沒有自動補答案。此為必要的共同輸出介面移植，不等同原75案輸出格式，也未驗證一般自由聊天。',
           '嚴格完成率：答案值與狀態正確、必要工具已執行且逐題證據欄位完整。遺漏率：沒有對應id的非空答案。已列id但答錯、證據缺失或引用未完整者，與漏答分開。另列內容正確率及純引用缺列的補充拆解，不能把引用缺列說成只回答一兩題。',
           '', '## 四類結果（每組分母相同）','',
           '|類型|每組任務／題數|ReAct嚴格完成|CreditGuard嚴格完成|ReAct遺漏|CreditGuard遺漏|','|---|---:|---:|---:|---:|---:|']
    for name in FAMILIES:
        a=family[(family['mode']=='react')&(family.family==name)].iloc[0]
        b=family[(family['mode']=='creditguard')&(family.family==name)].iloc[0]
        lines.append(f'|{NAMES[name]}|{int(a.tasks)}／{int(a.questions)}|{int(a.correct_questions)}/{int(a.questions)}（{a.question_completion_rate:.1%}）|{int(b.correct_questions)}/{int(b.questions)}（{b.question_completion_rate:.1%}）|{int(a.omitted_questions)}/{int(a.questions)}（{a.omission_rate:.1%}）|{int(b.omitted_questions)}/{int(b.questions)}（{b.omission_rate:.1%}）|')
    lines+=['','## 是否只回答一兩題','',
            '|流程|非空回覆題數／全部題數|嚴格全題完成任務|整個任務只答1–2題|預算／未完成任務|','|---|---:|---:|---:|---:|']
    for mode in ('react','creditguard'):
        g=episodes[episodes['mode']==mode]
        lines.append(f'|{mode}|{int(g.addressed.sum())}/{int(g.requested.sum())}|{int(g.all_complete.sum())}/{len(g)}|{int(g.only_one_or_two.sum())}/{len(g)}|{int(g.budget_incomplete.sum())}/{len(g)}|')
    lines+=['','三輪追問每段共6題，依1＋2＋3題順序揭露。第一輪只答1題、第二輪答2題是正常安排；僅答1–2題指整段對話或單輪完整任務總共只回覆1–2個非空答案。','',
            '## 成本與四類等權平均','',
            '|流程|嚴格完成率|遺漏率|工具／任務|回傳token／任務|模型評估／任務|非節流秒／任務|','|---|---:|---:|---:|---:|---:|---:|']
    for mode in ('react','creditguard'):
        x=macro.loc[mode]
        lines.append(f'|{mode}|{x.question_completion_rate:.1%}|{x.omission_rate:.1%}|{x.avg_tools:.2f}|{x.avg_tokens:.0f}|{x.avg_model_evaluations:.2f}|{x.avg_active_seconds:.2f}|')
    lines+=['','每類先計平均，再對四類等權平均，避免不同問法重複3次而加重其權重。成本分母是單輪任務或整段三輪對話，與原75案結果分開。token為已回傳usage，未估失敗請求未回傳的用量，不假設美元費用。耗時含API往返及重試、扣除刻意節流，不能據單次數值主張穩定速度優勢。',
            '', '## 補充答案內容拆解','',
            '此拆解是在檢查第一筆回覆後，為區分「答案內容不對」與「逐題證據引用未列全」而加入的描述性診斷；原先凍結的主要嚴格完成率不更改。','',
            '|流程|答案欄位與內容符合契約|僅因引用未列全未通過|補充語義核心正確|','|---|---:|---:|---:|']
    for mode,g in details.groupby('mode'):
        lines.append(f'|{mode}|{int(g.content_correct.sum())}/{len(g)}|{int(g.citation_only_failure.sum())}/{len(g)}|{int(g.semantic_core_correct.sum())}/{len(g)}|')
    lines+=['','補充語義核心檢查只處理referral與decision的同義鍵，以及已問帳單、也實際測帳單時省略group標籤的情況；在全輪結果完成後加入，不改主要嚴格分數、不改原始答案，不當作新的確認性指標。不能把格式不符全說成信用判斷錯誤。',
            '', '## 實際失敗案例與解讀','',
            'CreditGuard的G008三輪對話：第1輪先嘗試缺少sensitivity的finish而被拒，補測後第7步才接受第1輪；第8步答第2輪，第9步執行第3輪要求的group_test，已無第10步finish預算，因此最後3題未回覆。這是共用預算下結案／補測的取捨，不能說CreditGuard已全面解決多輪漏答。',
            '原驗證器會驗證每輪finish的核心信用報告，並不驗證answers內的各題一致性。例如G005的核心報告可含完整問題代碼，但逐題issues回答仍漏BORDERLINE；G010的最敏感欄位也有答錯。此補測揭露原75案指標未涵蓋的介面與逐題限制。',
            '後續可研究保留最終回覆步數、分階段驗證及預算不足時明示已答／未完成清單；本輪尚未修改Agent，沒有把修補後結果混入此比較。']
    lines+=['','## 未見組合與限制','',
            '新複合組合為'+ '、'.join('+'.join(c) for c in protocol['novel_combinations'])+'；它們在先前105案的問題代碼組合中未出現。這驗證所選組合，並不涵蓋所有未知異常。',
            '每類僅3名獨立客戶、每種問法單次執行，因此只作描述性探索，不宣稱新測試的優勢達統計顯著。原75案確認性結果保留，不能把兩輪樣本數或指標相加。',
            '回覆受結構化JSON格式、700輸出token及固定信用政策限制；未驗證自由自然語言答覆、長期記憶、跨領域問題、人工專家判斷、公平與隱私。若未觀察到只答一兩題，也不能宣稱永遠不漏答。',
            '', '## 可追溯資料','',
            'preregistration.json、frozen_manifest.json、episodes_public.json、gold_private.json、question_scores.csv、episode_scores.csv、family_summary.csv、turn_scores.csv、answer_diagnostics.csv、audit.json及36份runs。']
    (OUT/'REPORT_SECTION.md').write_text('\n'.join(lines),encoding='utf-8')
    total=episodes.groupby('mode')[['requested','addressed','correct','omitted','all_complete','only_one_or_two','budget_incomplete']].sum().to_dict(orient='index')
    verdict={'original_75_case_results_unchanged':True,'new_study_exploratory':True,'totals':total,
             'equal_family_macro':macro.to_dict(orient='index')}
    (OUT/'verdict.json').write_text(json.dumps(verdict,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'audit_passed':True,'actions':actions,'token_overshoots':budgets,'totals':total},ensure_ascii=False),flush=True)


if __name__=='__main__':main()
