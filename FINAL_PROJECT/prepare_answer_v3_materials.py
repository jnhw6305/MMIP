"""Actual completed v3 results, including raw/compiled attribution and overruns."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from update_final_doc import replace_text

ROOT=Path(__file__).resolve().parent;WS=ROOT.parent
OUT=ROOT/'outputs/answer_v3_20261217';BUILD=WS/'work/final-deck-answer-v3-20261217';PUB=WS/'outputs/final_presentation_answer_v3_20261217'
COMPACT=ROOT/'outputs/answer_v3_compact_20261217'
RUNTIME=Path('C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1215-218-0_26.1215.218.0_x64__3k8sg7r9htsxt/dependencies')
LABELS={'react':'ReAct原始回覆','creditguard_v3':'CreditGuard v3交付','creditguard_v3_raw':'v3編譯前提案','react_same_compiler':'ReAct＋相同編譯（離線）'}

def csv_rows(name):
    with (OUT/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))

def main():
    status=json.loads((OUT/'status.json').read_text(encoding='utf-8'));assert status['status']=='complete' and status['completed']==24
    s={r['arm']:r for r in csv_rows('summary.csv')};e=csv_rows('episode_scores.csv')
    assert len(e)==48
    stats=json.loads((OUT/'paired_statistics.json').read_text(encoding='utf-8'))
    audit=json.loads((OUT/'audit.json').read_text(encoding='utf-8'))
    assert json.loads((COMPACT/'status.json').read_text(encoding='utf-8'))['status']=='complete'
    with (COMPACT/'summary.csv').open(encoding='utf-8-sig') as f:t={v['arm']:v for v in csv.DictReader(f)}
    with (COMPACT/'episode_scores.csv').open(encoding='utf-8-sig') as f:compact_episodes=list(csv.DictReader(f))
    compact_audit=json.loads((COMPACT/'audit.json').read_text(encoding='utf-8'))
    compact_stats=json.loads((COMPACT/'paired_statistics.json').read_text(encoding='utf-8'))
    diagnosis=json.loads((OUT/'v2_error_diagnosis.json').read_text(encoding='utf-8'))
    r=s['react'];c=s['creditguard_v3'];raw=s['creditguard_v3_raw'];control=s['react_same_compiler']
    pct=lambda row:100*float(row['equal_customer_strict'])
    tr=t['react'];tc=t['creditguard_v3'];tcontrol=t['react_same_compiler']
    compact_labels={'react':'ReAct原始回覆','creditguard_v3':'v3.1精簡版交付','creditguard_v3_raw':'v3.1編譯前提案','react_same_compiler':'ReAct＋相同編譯（離線）'}
    compact_outcome=f'另6名全新客戶的v3.1精簡提示驗證中，ReAct／v3.1每客戶等權嚴格完成率{pct(tr):.1f}%／{pct(tc):.1f}%，合計{tr["correct"]}/42／{tc["correct"]}/42題；漏答{tr["omitted"]}／{tc["omitted"]}題，平均token {float(tr["avg_tokens"]):,.0f}／{float(tc["avg_tokens"]):,.0f}。'
    compact_attribution=('同編譯層ReAct控制也達相同完成率，優勢主要來自程式編譯協助，不能宣稱v3.1自主規劃較優。' if abs(pct(tc)-pct(tcontrol))<1e-8 else '同層控制另列，不能將規劃與程式編譯的作用混為LLM推理提升。')
    compact_budget=[]
    for arm in ['react','creditguard_v3','creditguard_v3_raw','react_same_compiler']:
        group=[v for v in compact_episodes if v['arm']==arm]
        compact_budget.append({'arm':arm,'token_overrun_dialogues':sum(int(v['tokens'])>40000 for v in group),
                               'budget_gated_equal_customer_strict':sum(float(v['strict_rate']) if int(v['tokens'])<=40000 else 0 for v in group)/6})
    with (COMPACT/'budget_sensitivity.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(compact_budget[0]));w.writeheader();w.writerows(compact_budget)
    token_gap=100*(float(c['avg_tokens'])/float(r['avg_tokens'])-1)
    control_equal=abs(pct(control)-pct(c))<1e-8
    attribution=('ReAct加上相同編譯層也達到相同嚴格完成率，結果主要支持證據編譯層的作用，未證明CreditGuard規劃能力較優。' if control_equal else
                 '同編譯層控制另列；差異可能含工具蒐集、題意路由與驗證的影響，不能單獨歸因於LLM推理能力。')
    outcome=f'12名新客戶中，ReAct／v3交付嚴格完成率（每客戶等權）為{pct(r):.1f}%／{pct(c):.1f}%；逐題合計{r["correct"]}/84／{c["correct"]}/84，漏答{r["omitted"]}／{c["omitted"]}題；v3平均token相對差{token_gap:+.1f}%。'
    budget=[]
    for arm in ['react','creditguard_v3','react_same_compiler','creditguard_v3_raw']:
        group=[v for v in e if v['arm']==arm]
        compliant=sum(float(v['strict_rate']) if int(v['tokens'])<=40000 else 0 for v in group)/12
        budget.append({'arm':arm,'token_overrun_dialogues':sum(int(v['tokens'])>40000 for v in group),'budget_gated_equal_customer_strict':compliant})
    with (OUT/'budget_sensitivity.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(budget[0]));w.writeheader();w.writerows(budget)
    budget_text='；'.join(f'{LABELS[v["arm"]]}超門檻{v["token_overrun_dialogues"]}/12段，將超額整段計未符合預算後的嚴格完成率{100*v["budget_gated_equal_customer_strict"]:.1f}%' for v in budget if v['arm'] in ['react','creditguard_v3'])
    sections=['# CreditGuard v3逐題答案與證據編譯實測','',outcome,'',attribution,'',
      '|呈現方式|回覆|嚴格完成（合計）|每客戶等權嚴格完成|漏答|整段全對|', '|---|---:|---:|---:|---:|---:|']
    for arm in ['react','creditguard_v3','creditguard_v3_raw','react_same_compiler']:
        v=s[arm];sections.append(f'|{LABELS[arm]}|{v["addressed"]}/84|{v["correct"]}/84|{pct(v):.1f}%|{v["omitted"]}/84|{v["all_complete"]}/12|')
    sections+=['','兩組實際API執行，共24次；原始提案及同編譯層控制是同批紀錄的離線診斷，並非另外兩組獨立LLM重跑。v3原始提案已受編譯後歷史影響，不能當作獨立無編譯消融。','',
      f'預先固定主要差：{100*stats["difference"]:+.2f}個百分點；12客戶配對exact sign-flip p={stats["exact_two_sided_signflip_p"]:.6g}；20000次客戶配對bootstrap區間[{100*stats["paired_customer_bootstrap_ci95"][0]:.2f},{100*stats["paired_customer_bootstrap_ci95"][1]:.2f}]個百分點。探索性小樣本，不能外推所有Agent或真實授信成效。','',
      '共同限制為9行動、9生成請求、單次輸出700token、40000回傳token停止門檻。最後一次請求可能回傳後超過門檻；不是絕對硬上限。'+budget_text+'。這項硬預算敏感性分析在首筆v3超額後加入，未改動凍結主要評分或選擇性重跑。','',
      '來源：preregistration.json、frozen_manifest.json、runs/、question_scores.csv、episode_scores.csv、summary.csv、paired_statistics.json、v2_error_diagnosis.csv、audit.json、budget_sensitivity.csv。']
    (OUT/'REPORT_SECTION.md').write_text('\n'.join(sections),encoding='utf-8')
    compact_lines=['# v3.1精簡提示：獨立新客戶成本確認','',compact_outcome,'',compact_attribution,'',
                   '此版本因初版v3超額而開發，排除先前135名及初版全部12名預留客戶，再凍結6名新客戶；不是原12案選擇性重跑。不合併兩輪樣本。',
                   '', '|呈現方式|回覆|嚴格完成合計|每客戶等權|漏答|平均token|','|---|---:|---:|---:|---:|---:|']
    for a in ['react','creditguard_v3','creditguard_v3_raw','react_same_compiler']:
        v=t[a];compact_lines.append(f'|{compact_labels[a]}|{v["addressed"]}/42|{v["correct"]}/42|{pct(v):.1f}%|{v["omitted"]}/42|{float(v["avg_tokens"]):,.0f}|')
    compact_lines+=['','同模型、工具、9步與40000token停止門檻；本輪實際超額次數另列budget_sensitivity.csv，不能保證未來永不超額。6名獨立客戶，探索性確認，不作新的普遍優越或確認性顯著宣稱。']
    compact_lines+=['',f'每客戶等權配對差{100*compact_stats["difference"]:.2f}個百分點；exact sign-flip p={compact_stats["exact_two_sided_signflip_p"]:.4f}，未達0.05。小樣本bootstrap區間不替代此exact檢定，也不合併初版12人宣稱最新版本顯著。']
    (COMPACT/'REPORT_SECTION.md').write_text('\n'.join(compact_lines),encoding='utf-8')
    source=ROOT/'outputs/budget_v2_20261217/CreditGuard_Final_Report_BudgetV2_20261217.docx'
    doc=Document(source);anchor=next(p for p in doc.paragraphs if p.text=='16. 結論' and p.style.name=='Heading 1')
    for p in list(doc.paragraphs):
        if p.text=='16. 結論':
            if p.style.name=='Heading 1':replace_text(p,'17. 結論')
            else:
                replace_text(p,'16. v3逐題答案與證據編譯實測');extra=doc.add_paragraph('17. 結論',p.style);p._p.addnext(extra._p)
        elif p.text.startswith('期末已完成改善版HGB預測器'):
            start=p.text.index('原版曾因9步耗盡漏答3題')
            replace_text(p,p.text[:start]+'v2修復多輪漏答但逐題品質不足；v3加入明確揭露的證據編譯層，另12名新客戶結果另列。'+compact_outcome+compact_attribution+'最新6人為探索性，exact p=0.0625，未達0.05。')
        elif p.text.startswith('後續CreditGuard v2將中途回覆與完整結案分階段驗證'):
            follow=doc.add_paragraph('v3後續改進結果：'+outcome+attribution+compact_outcome+compact_attribution+'編譯只讀已觀察工具結果，保留模型原提案及每題修正差異；不合併先前各輪樣本。','Normal');p._p.addnext(follow._p)
    def para(text,style='Normal'):
        p=doc.add_paragraph(text,style);anchor._p.addprevious(p._p);return p
    def table(headers,values,widths):
        t=doc.add_table(rows=1,cols=len(headers));t.autofit=False
        for i,h in enumerate(headers):t.rows[0].cells[i].text=h;t.columns[i].width=Inches(widths[i])
        for row in values:
            for cell,value in zip(t.add_row().cells,row):cell.text=str(value)
        for ri,row in enumerate(t.rows):
            row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
            if ri==0:row._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
            for ci,cell in enumerate(row.cells):
                cell.width=Inches(widths[ci])
                sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'17365D' if ri==0 else ('F4F7FA' if ri%2 else 'FFFFFF'));cell._tc.get_or_add_tcPr().append(sh)
                for p in cell.paragraphs:
                    p.paragraph_format.space_after=Pt(3)
                    if ri==0:p.paragraph_format.keep_with_next=True
                    for run in p.runs:
                        run.font.name='Microsoft JhengHei';run.font.size=Pt(9);run.bold=ri==0
                        if ri==0:run.font.color.rgb=RGBColor(255,255,255)
        anchor._p.addprevious(t._tbl);para('')
    h=para('16. v3逐題答案與證據編譯實測','Heading 1');h.paragraph_format.page_break_before=True
    para('16.1 v2失敗原因與修正','Heading 2')
    para('v2在6名新客戶的36題中，14題嚴格通過、22題未通過；互斥主因如下。另有17題含引用缺漏，其中部分同時有格式或值錯誤。這不是全部信用判斷錯誤，也不是漏答。先前65.5%是四類等權、不同樣本的結果；同3名回歸客戶v2仍為12/18，不能把不同測試組合直接解釋為同案例退步。')
    table(['互斥失敗主因','題數','v3修正'],[['引用不足',13,'由實際依賴工具建立逐題引用'],['缺少必要欄位',4,'依題型輸出固定欄位與型別'],['錯值／問題代碼漏列',5,'由已觀察結果及公開政策編譯'],['漏答',0,'保留分階段回覆與整段預算']], [1.8,.55,4.0])
    para('新增答案編譯層接受LLM選擇的公開題型kind及目前題號，僅讀取已執行工具的觀察值，不讀測試gold、不查資料集、不執行新工具。缺題號、未知題型或缺證據時不合成答案，而回報驗證問題。LLM仍自主選工具、參數及題意路由；數值、格式與引用的最終一致性包含程式協助，不能視為純LLM自行答對。')
    para('16.2 未測案例與受控設計','Heading 2')
    para('排除先前123名客戶，另取12名新客戶，六類情境各2人；涵蓋一般、臨界、相關特徵、模型分歧、資料異常及文字注入。6人每輪1＋2＋3題，另6人3＋2＋3題；題序、題號及中文問法打散，後輪才揭露問題，兩組每組84題。全部程式、案例、評分與順序在首次新案例API前凍結，沒有依結果再調整策略或選擇性重跑。')
    para('共同使用Gemini 3.1 Flash-Lite、temperature=0、原HGB／RF計算工具及訓練示例；finish／verify的kind路由欄位對兩組共同提供。整段三輪共用9行動、9生成請求與40000token停止門檻，單次輸出700token，計算實際工具、模型評估、token與非節流耗時。')
    para('16.3 主要結果與編譯歸因控制','Heading 2');para(outcome)
    table(['呈現方式','回覆','嚴格完成\n（合計）','客戶等權','整段全對'],[[LABELS[a],f'{s[a]["addressed"]}/84',f'{s[a]["correct"]}/84',f'{pct(s[a]):.1f}%',f'{s[a]["all_complete"]}/12'] for a in ['react','creditguard_v3','creditguard_v3_raw','react_same_compiler']], [2.05,.85,1.1,1.0,1.35])
    para(sections[-7]);para(attribution)
    para(f'主要指標預先固定為每客戶等權嚴格逐題完成率；配對差{100*stats["difference"]:+.2f}個百分點，雙尾exact sign-flip p={stats["exact_two_sided_signflip_p"]:.6g}，客戶配對bootstrap95%區間[{100*stats["paired_customer_bootstrap_ci95"][0]:.2f},{100*stats["paired_customer_bootstrap_ci95"][1]:.2f}]個百分點。分析單位為12名獨立客戶，不能把84題當作84名獨立客戶；結果為探索性，不併入原75案檢定。')
    para('16.4 成本、超門檻與稽核','Heading 2')
    table(['實際API組別','平均工具','平均token','非節流秒數'],[[LABELS[a],f'{float(s[a]["avg_tools"]):.2f}',f'{float(s[a]["avg_tokens"]):,.0f}',f'{float(s[a]["avg_active_seconds"]):.2f}'] for a in ['react','creditguard_v3']],[2.65,1.0,1.35,1.35])
    para(f'ReAct同編譯層控制的額外本機CPU平均{1000*float(control["avg_compiler_extra_seconds"]):.3f}毫秒／對話，不產生新增LLM或信用工具呼叫；v3編譯耗時已包含實際執行時間。API波動及單次執行不能支持穩定速度優勢。')
    para('40000是請求前判斷的停止門檻，最後一請求可能回傳後超出，不能宣稱硬上限。'+budget_text+'。補充硬預算敏感性分析在首筆超額後加入，主要凍結評分與原始執行不變；不刪除超額案例。')
    para(f'稽核：{audit["provider_action_parameter_matches"]}次實際行動對應原始模型輸出，{audit["compiled_answer_events"]}個逐題編譯事件可重播，未暗中新增題號或工具呼叫。原與新凍結雜湊、最終核心驗證均通過。原始提案、交付答案、引用依賴及修正事件完整保留。')
    para('研究限制：相同歷史資料集與公開政策衍生gold；數值編譯與評分政策相關，沒有獨立授信專家標籤。此比較支持受控工具系統的交付可靠性，不代表純LLM推理、違約分類Accuracy、所有公開Agent或真實銀行部署成效。'+sections[-1])
    para('16.5 精簡提示版本的獨立新客戶確認','Heading 2')
    para('初版v3在合法案例的提示及歷史訊息成本偏高，因而另做v3.1精簡領域提示與剩餘預算提示。計算工具、答案編譯器、分階段驗證及ReAct基準均保留；僅縮短CreditGuard提示，不刪除已觀察事實。此修正在看到初版超額後提出，於精簡版首次API之前以另外6名新客戶凍結；兩輪資料不可合併宣稱預先確認性結果。')
    para(compact_outcome)
    table(['呈現方式','回覆','嚴格完成','客戶等權','整段全對'],[[compact_labels[a],f'{t[a]["addressed"]}/42',f'{t[a]["correct"]}/42',f'{pct(t[a]):.1f}%',f'{t[a]["all_complete"]}/6'] for a in ['react','creditguard_v3','creditguard_v3_raw','react_same_compiler']],[2.05,.85,1.1,1.0,1.35])
    para(compact_attribution)
    para(f'此6客戶配對主指標差{100*compact_stats["difference"]:.2f}個百分點，exact sign-flip p={compact_stats["exact_two_sided_signflip_p"]:.4f}，未達0.05；不能合併初版12人結果替最新版本宣稱顯著。小樣本bootstrap區間不替代此exact檢定。')
    table(['實際API組別','平均工具','平均token','非節流秒數'],[[compact_labels[a],f'{float(t[a]["avg_tools"]):.2f}',f'{float(t[a]["avg_tokens"]):,.0f}',f'{float(t[a]["avg_active_seconds"]):.2f}'] for a in ['react','creditguard_v3']],[2.65,1.0,1.35,1.35])
    para('精簡版共同停止門檻與實際預算檢查：'+'；'.join(f'{compact_labels[v["arm"]]}超額{v["token_overrun_dialogues"]}/6段，超額視為未符合預算後嚴格完成{100*v["budget_gated_equal_customer_strict"]:.1f}%' for v in compact_budget if v['arm'] in ['react','creditguard_v3'])+'。樣本僅6名，不保證未來所有對話都不漏答或不超額。')
    para(f'精簡版稽核：{compact_audit["provider_action_parameter_matches"]}次實際行動、{compact_audit["compiled_answer_events"]}個編譯事件可重播，凍結雜湊及原最終驗證通過。來源另存outputs/answer_v3_compact_20261217，不替換初版紀錄。')
    for name,caption in [('answer_quality.png','圖16-1　兩輪每客戶等權嚴格完成率；原提案與同編譯層為離線診斷，不是額外LLM重跑。'),('token_by_dialogue.png','圖16-2　逐段實際token；兩輪為不同新客戶，不合併樣本。40000為請求前停止門檻，可能在最後回傳後超額。')]:
        p=para('');p.paragraph_format.keep_with_next=True;p.add_run().add_picture(str(OUT/name),width=Inches(6.45))
        para(caption,'Caption Custom')
    doc.save(OUT/'CreditGuard_Final_Report_AnswerV3_20261217_REVIEW.docx')
    BUILD.mkdir(exist_ok=True,parents=True);PUB.mkdir(exist_ok=True,parents=True)
    oldbuild=WS/'work/final-deck-budget-v2-20261217';content=json.loads((oldbuild/'content.json').read_text(encoding='utf-8'))
    content['slides'][8]['title']='逐題證據編譯的效果與程式協助分開呈現'
    content['slides'][9]['title']='新版多輪分析的實際成本與token超額'
    content['slides'][11]['title']='研究貢獻：逐題答案與證據可追溯'
    content['slides'][8]['script']=f'v2失敗主要是十三題引用不足、四題缺欄位、五題錯值或漏代碼。v3由工具觀察編譯答案，保留原提案。初版十二人全部通過，但有token超額。精簡版另用六名新客戶，各四十二題，ReAct通過{tr["correct"]}題、v3.1通過{tc["correct"]}題。同編譯層ReAct也通過{tcontrol["correct"]}題，因此不能把改善全部歸功於LLM規劃。'
    content['slides'][9]['script']=f'這裡是六名新客戶的精簡版成本，平均token為ReAct {float(tr["avg_tokens"]):.0f}、v3.1 {float(tc["avg_tokens"]):.0f}。四萬仍是停止門檻，不保證未來不超額，實際超額次數也列出。兩輪結果分開，編譯成本已計入，不用單次API耗時宣稱穩定速度優勢。'
    content['slides'][11]['script']='原七十五案的證據完整性優勢保留，與新版逐題交付結果分開呈現。新版貢獻是可追溯的數值、格式和引用編譯。相同編譯層控制能檢查優勢來源，不能把程式幫助說成模型推理提升，也不能把探索性結果外推所有客戶。'
    content['slides'][2]['script']+='v3將逐題答案與證據依賴一起編譯，保留模型原提案及修正差異。'
    for i in [2,8,9,11,12]:content['slides'][i]['sources'].append('[13] 本研究v3，FINAL_PROJECT/outputs/answer_v3_20261217/；12新客戶、24次API分析、同編譯層離線歸因控制、停止門檻超額及逐題編譯稽核。')
    for i in [2,8,9,11,12]:content['slides'][i]['sources'].append('[14] 本研究v3.1精簡版，FINAL_PROJECT/outputs/answer_v3_compact_20261217/；6名不同新客戶、12次API分析、42題/組，與初版不合併。')
    (BUILD/'content.json').write_text(json.dumps(content,ensure_ascii=False,indent=2),encoding='utf-8')
    b=(oldbuild/'build.mjs').read_text(encoding='utf-8').replace('work/final-deck-budget-v2-20261217','work/final-deck-answer-v3-20261217').replace('outputs/final_presentation_budget_v2_20261217','outputs/final_presentation_answer_v3_20261217').replace('CreditGuard_期末實測成果_20261217_budget_v2_REVIEW3.pptx','CreditGuard_期末實測成果_20261217_answer_v3_REVIEW.pptx').replace('validation_v3.json','validation_v3_answer.json')
    start=b.index('// Updated frozen v2 paired dialogue results.');end=b.index('// 10. Human boundaries',start)
    rows=[[compact_labels[a],f'{t[a]["addressed"]}/42',f'{t[a]["correct"]}/42',f'{t[a]["omitted"]}/42',f'{t[a]["all_complete"]}/6'] for a in ['react','creditguard_v3','creditguard_v3_raw','react_same_compiler']]
    b1=next(v for v in compact_budget if v['arm']=='react');b2=next(v for v in compact_budget if v['arm']=='creditguard_v3')
    block=f'''// Actual v3 paired results, with explicit compiler attribution.
{{
 const s=slide(8,'下表為精簡版另6名新客戶。兩組實際API分析，另列同批紀錄離線控制','來源：[13–14] 下表逐題計數，各42題；客戶等權指標另列報告，兩輪不合併');
 table(s,['呈現方式','已回覆','嚴格完成','漏答','整段全對'],{json.dumps(rows,ensure_ascii=False)},62,162,[340,195,220,195,206],374,16);
 txt(s,'初版v3：12名新客戶完成率{pct(c):.1f}%，但合法案例有token超額',64,555,1150,42,17,C.navy,true);
 txt(s,'同編譯層控制用來辨別改善來源，不能單獨主張LLM推理提升',64,606,1150,33,16.5,C.teal,true);
}}
{{
 const s=slide(9,'精簡版6名新客戶，每段三輪。同9步、9生成請求及40,000token停止門檻','來源：[14] 實際usage與計時；門檻不保證硬上限，另列本輪實際超額');
 heading(s,'新版每段對話回傳token',62,184,550);
 singleCompare(s,[{float(tr['avg_tokens'])},{float(tc['avg_tokens'])}],{{left:72,top:250,width:540,height:310}},'#,##0',50000);
 table(s,['實際API平均成本','ReAct','v3.1'],[['工具次數','{float(tr['avg_tools']):.2f}','{float(tc['avg_tools']):.2f}'],['非節流秒數','{float(tr['avg_active_seconds']):.2f}','{float(tc['avg_active_seconds']):.2f}'],['token超額對話','{b1['token_overrun_dialogues']}/6','{b2['token_overrun_dialogues']}/6']],660,216,[252,153,153],286,16.5);
 txt(s,'超額整段視為未符合預算後，嚴格完成率',64,568,1148,32,17,C.navy,true);
 txt(s,'ReAct {100*b1['budget_gated_equal_customer_strict']:.1f}% / v3 {100*b2['budget_gated_equal_customer_strict']:.1f}%（事後補充分析）',64,609,1148,32,17,C.teal,true);
}}
'''
    b=b[:start]+block+b[end:]
    b=b.replace("'證據\\n驗證'","'逐題證據\\n編譯與驗證'")
    b=b.replace('驗證器只讀已取得的工具觀察，不讀評分gold，也不暗中補測','v2失敗：引用13題、格式4題、錯值5題。v3保留提案與逐題修正紀錄')
    b=b.replace('來源：[2–3] ReAct論文與作者程式、[10] 本研究react_credit.py','來源：[2–3] ReAct公開方法、[13–14] 本研究逐題證據編譯與稽核')
    b=b.replace('來源：[10] 75案實測與驗證稽核，另列原15案固定規則先導結果','來源：[10、13–14] 原75案與逐題證據編譯；固定規則僅原15案先導')
    b=b.replace('...[content.slides[12].sources.at(-1)]','...content.slides[12].sources.filter(v=>/\\[(11|12|13|14)\\]/.test(v))')
    b=b.replace('下表為原75案貢獻，v2多輪補測未支持整體品質優勢','原75案與新版逐題交付分開判讀，程式協助與LLM原提案分開列出')
    b=b.replace('新版漏答修復與嚴格品質分開判讀，不合併各輪樣本','v3增加逐題證據編譯與同層控制，不合併各輪樣本')
    b=b.replace('[11–12] 四類補測及多輪預算修正，原始紀錄、方案與逐題評分分開保留','[11–14] 四類補測、多輪預算修正與逐題證據編譯，分開保留原始紀錄')
    import re
    note=f'本研究2026/12/17 v3.1，outputs/answer_v3_compact_20261217/summary.csv；6名新客戶每段三輪平均token，ReAct {tr["avg_tokens"]}，CreditGuard v3.1 {tc["avg_tokens"]}。含程式編譯，停止門檻超額另列。'
    b=re.sub(r" 'ppt/charts/chart4.xml':[^\n]+", " 'ppt/charts/chart4.xml':"+json.dumps(note,ensure_ascii=False),b)
    (BUILD/'build.mjs').write_text(b,encoding='utf-8');shutil.copyfile(oldbuild/'chart_sources.py',BUILD/'chart_sources.py')
    subprocess.run([str(RUNTIME/'node/bin/node.exe'),'--check',str(BUILD/'build.mjs')],check=True)
    render=(oldbuild/'render_powerpoint.ps1').read_text(encoding='utf-8-sig').lstrip('\ufeff').replace('work\\final-deck-budget-v2-20261217','work\\final-deck-answer-v3-20261217').replace('outputs\\final_presentation_budget_v2_20261217','outputs\\final_presentation_answer_v3_20261217').replace('_budget_v2_REVIEW3','_answer_v3_REVIEW')
    (BUILD/'render_powerpoint.ps1').write_text(render,encoding='utf-8-sig')
    print('Actual v3 report and13-slide authoring drafts prepared; visual review required.')

if __name__=='__main__':main()
