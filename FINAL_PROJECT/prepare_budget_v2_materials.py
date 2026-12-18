"""Generate review drafts only after every frozen paired execution is available."""
import csv
import json
import shutil
import subprocess
from pathlib import Path
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from update_final_doc import replace_text

ROOT=Path(__file__).resolve().parent
WS=ROOT.parent
OUT=ROOT/'outputs/budget_v2_20261217'
BUILD=WS/'work/final-deck-budget-v2-20261217'
PUB=WS/'outputs/final_presentation_budget_v2_20261217'

def read_csv(name):
    with (OUT/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))

def main():
    status=json.loads((OUT/'status.json').read_text(encoding='utf-8'))
    assert status['status']=='complete' and status['completed']==18,'Incomplete: no publication drafts'
    rows=read_csv('episode_scores.csv');assert len(rows)==18
    assert all(not r['error'] for r in rows),'Service/engine error needs human review before material generation'
    results={}
    for split in ('regression','holdout'):
        for mode in ('react','creditguard'):
            rs=[r for r in rows if r['mode']==mode and r['split']==split]
            n=len(rs);requested=sum(int(r['requested']) for r in rs)
            results[split,mode]={'n':n,'requested':requested,'addressed':sum(int(r['addressed']) for r in rs),
                'correct':sum(int(r['correct']) for r in rs),'omitted':sum(int(r['omitted']) for r in rs),
                'incomplete':sum(r['budget_incomplete']=='True' for r in rs),
                'full':sum(r['all_complete']=='True' for r in rs),
                'tools':sum(float(r['tools']) for r in rs)/n,'tokens':sum(float(r['tokens']) for r in rs)/n,
                'seconds':sum(float(r['active_seconds']) for r in rs)/n}
    expected=json.loads((OUT/'gold_private.json').read_text(encoding='utf-8'))
    assert len({g['source_ID'] for g in expected})==9
    audit=[]
    for path in sorted((OUT/'runs').glob('*.json')):
        r=json.loads(path.read_text(encoding='utf-8'))
        assert r['tool_calls']<=9 and r['llm_calls']<=9
        if r['mode']=='creditguard':
            for step in r['trace']:
                if step['name']=='finish' and not step['result'].get('rejected_finish'):
                    assert step['args']['answers']==step['result']['answers'],'No answer rewriting'
        audit.append({'file':path.name,'actions':r['tool_calls'],'requests':r['llm_calls'],
                      'tokens':r['total_tokens'],'reported_token_threshold_overshoot':r['total_tokens']>40000})
    (OUT/'delivery_audit.json').write_text(json.dumps({'runs':audit,'answers_preserved':True},ensure_ascii=False,indent=2),encoding='utf-8')
    g8=next(r for r in rows if r['episode_id']=='G008_V1' and r['mode']=='creditguard')
    history=list((OUT/'service_failures').glob('*.json')) if (OUT/'service_failures').exists() else []
    report=['# CreditGuard v2多輪預算修正實測','',
      '3名舊客戶是回歸測試，6名新客戶為探索性留出測試。每位客戶三輪共6題，兩組各54題。相同Gemini 3.1 Flash-Lite、工具與整段9步／9生成請求／40000回傳token停止門檻。',
      '', '|切分／Agent|有回覆|嚴格完成|遺漏|未完成對話|平均工具|平均token|',
      '|---|---:|---:|---:|---:|---:|---:|']
    for (split,mode),r in results.items():
        report.append(f'|{split} / {mode}|{r["addressed"]}/{r["requested"]}|{r["correct"]}/{r["requested"]}|{r["omitted"]}/{r["requested"]}|{r["incomplete"]}/{r["n"]}|{r["tools"]:.2f}|{r["tokens"]:,.0f}|')
    finding=f'原G008新版回覆{g8["addressed"]}/6題、嚴格完成{g8["correct"]}/6題、遺漏{g8["omitted"]}題，工具行動{g8["tools"]}次。原版該案例因9步耗盡漏答3題；回歸改善不能當作獨立新客戶證據。'
    report+=['',finding,'',f'額度中斷紀錄保留{len(history)}份；零成功生成的429按續跑補充規則接續，未選擇性重跑有效對話。服務中斷不當作ReAct分析漏答。',
      '', '嚴格完成同時要求數值、格式及逐題證據引用；錯答與引用缺漏不全是漏答。新樣本僅6名，結果為描述性，不作新顯著性或全面優越宣稱。原75案及先前四類補測分開保留。',
      '', '來源：preregistration.json、frozen_manifest.json、BUDGET_V2_STUDY.md中的續跑補充、question_scores.csv、episode_scores.csv、summary.csv、runs/及service_failures/。']
    (OUT/'REPORT_SECTION.md').write_text('\n'.join(report),encoding='utf-8')
    source=ROOT/'outputs/robustness_20261217/CreditGuard_Final_Report_Robustness_20261217.docx'
    doc=Document(source);anchor=next(p for p in doc.paragraphs if p.style.name=='Heading 1' and p.text=='15. 結論')
    hr=results['holdout','react'];hc=results['holdout','creditguard']
    quality_gap=100*(hc['correct']-hr['correct'])/hc['requested']
    token_gap=100*(hc['tokens']/hr['tokens']-1)
    interpretation=f'6名新客戶中，v2相較ReAct嚴格完成率差{quality_gap:+.1f}個百分點，平均token差{token_gap:+.1f}%。回覆齊全不等於品質提升；本輪未支持新版具有整體品質優勢。'
    (OUT/'REPORT_SECTION.md').write_text('\n'.join(report)+'\n\n'+interpretation+'\n',encoding='utf-8')
    for p in list(doc.paragraphs):
        if p.text=='15. 結論':
            if p==anchor or p.style.name=='Heading 1':replace_text(p,'16. 結論')
            else:
                replace_text(p,'15. 多輪預算修正與重新比較')
                extra=doc.add_paragraph('16. 結論',p.style);p._p.addnext(extra._p)
        elif p.text.startswith('期末已完成改善版HGB預測器'):
            old_tail='兩組皆未出現整項任務只答1–2題，但CreditGuard有一段三輪對話因共用9步預算耗盡而漏答3題；因此不能宣稱完全避免漏答。'
            new_tail=f'原版曾因9步耗盡漏答3題；v2修正後該案例回覆{g8["addressed"]}/6題。另6名新客戶中，ReAct／v2回覆{hr["addressed"]}/36、{hc["addressed"]}/36題，嚴格完成{hr["correct"]}/36、{hc["correct"]}/36題，仍屬探索性結果。'
            assert old_tail in p.text
            replace_text(p,p.text.replace(old_tail,new_tail))
        elif p.text.startswith('探索性多問題補測中，ReAct回覆120/120題'):
            replace_text(p,p.text.replace('CreditGuard','原版CreditGuard'))
            follow=doc.add_paragraph(f'後續CreditGuard v2將中途回覆與完整結案分階段驗證；原G008回覆{g8["addressed"]}/6題、漏答{g8["omitted"]}題，嚴格完成{g8["correct"]}/6題。6名新客戶中，ReAct／v2回覆{hr["addressed"]}/36、{hc["addressed"]}/36題，嚴格完成{hr["correct"]}/36、{hc["correct"]}/36題。'+interpretation+'新客戶樣本小，改善範圍依第15章實測結果判讀。','Normal')
            p._p.addnext(follow._p)
    def para(text,style='Normal'):
        p=doc.add_paragraph(text,style);anchor._p.addprevious(p._p);return p
    h=para('15. 多輪預算修正與重新比較','Heading 1');h.paragraph_format.page_break_before=True
    para('15.1 修正原因與驗證範圍','Heading 2')
    para('原版在每輪回覆皆要求完整信用審查，導致前輪提前耗用工具與退回步數。新版允許中途暫時回覆，只在最後一輪執行原完整證據驗證；每步提示剩餘預算，並要求保留各輪finish步數。當輪題號須齊全、答案非空、引用工具確已觀察。程式不合成或修正逐題答案。')
    para(report[2]);para('兩組皆知道總輪數，後輪題目仍逐輪揭露。新版與ReAct在凍結案例及隨機執行順序下重新實測。回歸與留出切分分開呈現，新版策略不依留出結果調整。這是驗證與規劃組合的改善，不代表基礎LLM能力單獨提高。')
    para('15.2 回覆、嚴格完成與成本','Heading 2')
    t=doc.add_table(rows=1,cols=6);t.autofit=False
    widths=[1.25,1.05,1.05,.8,1.05,1.15]
    headers=['切分／Agent','有回覆','嚴格完成','遺漏','未完成對話','平均token']
    for i,value in enumerate(headers):t.rows[0].cells[i].text=value;t.columns[i].width=Inches(widths[i])
    for (split,mode),r in results.items():
        name=('回歸' if split=='regression' else '新客戶')+'\n'+('ReAct' if mode=='react' else 'CreditGuard v2')
        values=[name,f'{r["addressed"]}/{r["requested"]}',f'{r["correct"]}/{r["requested"]}',f'{r["omitted"]}/{r["requested"]}',f'{r["incomplete"]}/{r["n"]}',f'{r["tokens"]:,.0f}']
        for cell,value in zip(t.add_row().cells,values):cell.text=value
    for ri,row in enumerate(t.rows):
        row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
        if ri==0:row._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
        for cell in row.cells:
            sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'17365D' if ri==0 else ('F4F7FA' if ri%2 else 'FFFFFF'));cell._tc.get_or_add_tcPr().append(sh)
            for p in cell.paragraphs:
                p.paragraph_format.space_after=Pt(4)
                for run in p.runs:
                    run.font.name='Microsoft JhengHei';run.font.size=Pt(9);run.bold=ri==0
                    if ri==0:run.font.color.rgb=RGBColor(255,255,255)
    anchor._p.addprevious(t._tbl);para('');para(finding)
    para(interpretation)
    para('G008逐題診斷：新版第4題回報正確群組變化值但省略group欄位，第5題漏列DISAGREEMENT，第6題轉介決策正確但引用未列全。這三題都已回覆，嚴格未通過的原因各異；原完整核心報告驗證不能取代逐題答案正確性檢查。此診斷不更動凍結評分或原始回覆。')
    for split in ('regression','holdout'):
        r=results[split,'react'];c=results[split,'creditguard']
        para(f'{"回歸" if split=="regression" else "6名新客戶"}：ReAct／CreditGuard v2平均工具{r["tools"]:.2f}／{c["tools"]:.2f}次，平均非節流耗時{r["seconds"]:.2f}／{c["seconds"]:.2f}秒，平均token {r["tokens"]:,.0f}／{c["tokens"]:,.0f}。成本按整段三輪計算，未換算假設美元費率。')
    para('15.3 服務紀錄與研究限制','Heading 2')
    para(report[-5]);para(report[-3]);para(report[-1])
    doc.save(OUT/'CreditGuard_Final_Report_BudgetV2_20261217_REVIEW.docx')
    BUILD.mkdir(parents=True,exist_ok=True);PUB.mkdir(parents=True,exist_ok=True)
    oldbuild=WS/'work/final-deck-20261217'
    content=json.loads((oldbuild/'content.json').read_text(encoding='utf-8'))
    content['slides'][6]['title']='原75案：完整分析成功率提升25.3個百分點'
    content['slides'][8]['title']='原案例已修復漏答，新版多輪品質仍待改善'
    content['slides'][9]['title']='原75案與新版多輪分析成本分開呈現'
    hr=results['holdout','react'];hc=results['holdout','creditguard']
    content['slides'][8]['script']=f'原版每輪都驗證整份報告，容易提前耗盡預算。新版改成中途暫時回覆，最後完整驗證，並保留回覆步數。原漏答案例G008新版回覆{g8["addressed"]}題、漏{g8["omitted"]}題。但六名新客戶中，兩組各三十六題，嚴格完成為ReAct {hr["correct"]}題、新版{hc["correct"]}題。這輪只支持原案例交付修復，沒有證實整體品質優勢。'
    content['slides'][9]['script']=f'左圖保留原七十五案成本，右表是這次六名新客戶的三輪對話成本。平均token為ReAct {hr["tokens"]:.0f}、新版CreditGuard {hc["tokens"]:.0f}。工具次數與時間也列出，應與回覆覆蓋及嚴格完成一起判讀，不能只用單次速度宣稱優勢。'
    for i in [2,8,9,12]:content['slides'][i]['sources'].append('[12] 本研究多輪預算修正，FINAL_PROJECT/outputs/budget_v2_20261217/，preregistration、summary、逐題評分及原始runs。回歸3人、新客戶6人，分開呈現。')
    content['slides'][2]['script']+='新版多輪中途回覆採分階段驗證，完整結案仍保留原驗證。'
    (BUILD/'content.json').write_text(json.dumps(content,ensure_ascii=False,indent=2),encoding='utf-8')
    b=(oldbuild/'build.mjs').read_text(encoding='utf-8')
    b=b.replace('presentations/26.1215.10338/skills/presentations','presentations/26.1216.11921/skills/presentations')
    b=b.replace('work/final-deck-20261217','work/final-deck-budget-v2-20261217').replace('outputs/final_presentation_20261217','outputs/final_presentation_budget_v2_20261217').replace('CreditGuard_期末實測成果_20261217_v2.pptx','CreditGuard_期末實測成果_20261217_budget_v2_REVIEW3.pptx').replace('validation_v2.json','validation_v3.json')
    start=b.index('// Added coverage findings;');end=b.index('// 10. Human boundaries',start)
    display=[]
    for (split,mode),r in results.items():
        display.append([('回歸3人' if split=='regression' else '新客戶6人')+'\n'+('ReAct' if mode=='react' else 'CreditGuard v2'),f'{r["addressed"]}/{r["requested"]}',f'{r["correct"]}/{r["requested"]}\n{100*r["correct"]/r["requested"]:.1f}%',f'{r["omitted"]}/{r["requested"]}',f'{r["incomplete"]}/{r["n"]}'])
    tablejson=json.dumps(display,ensure_ascii=False)
    g8text=f'原G008：新版回覆{g8["addressed"]}/6題，漏答{g8["omitted"]}題，工具{g8["tools"]}次'
    delta=100*(hc['tokens']/hr['tokens']-1)
    block=f'''// Updated frozen v2 paired dialogue results.
{{
 const s=slide(8,'3名舊客戶回歸、6名新客戶。每組9段三輪對話、54題，共用9步預算','來源：[12] 新版配對實測。嚴格完成含數值、格式與證據引用，與漏答分開');
 table(s,['切分／Agent','有回覆','嚴格完成','遺漏','未完成對話'],{tablejson},62,162,[280,220,220,218,218],374,16.5);
 txt(s,{json.dumps(g8text,ensure_ascii=False)},64,558,1150,40,18,C.navy,true);
 txt(s,'中途暫時回覆，最後完整驗證。新客戶結果為小樣本探索性描述',64,606,1150,33,17,C.teal,true);
}}
{{
 const s=slide(9,'左為原75案每案token。右為本輪6名新客戶每段三輪對話成本','來源：[10、12] usage及實際計時。新舊實驗不混合，不換算假設美元費率');
 heading(s,'原75案回傳token／案',62,184,550);
 singleCompare(s,[+r.avg_tokens,+c.avg_tokens],{{left:72,top:250,width:540,height:310}},'#,##0',20000);
 table(s,['新客戶平均成本','ReAct','CreditGuard v2'],[['工具次數','{hr["tools"]:.2f}','{hc["tools"]:.2f}'],['回傳token','{hr["tokens"]:,.0f}','{hc["tokens"]:,.0f}'],['非節流秒數','{hr["seconds"]:.2f}','{hc["seconds"]:.2f}']],660,216,[252,153,153],286,16.5);
 txt(s,'新版相對ReAct token差 {delta:+.1f}%',670,540,540,62,18,C.teal,true);
 txt(s,'單次API實驗與6名新客戶不足以支持穩定速度或全面優勢',64,615,1150,28,15,C.muted);
}}
'''
    b=b[:start]+block+b[end:]
    b=b.replace("'強制驗證，缺證據不結案'","'完整結案需驗證證據'")
    b=b.replace('多問題回覆覆蓋與證據完整性分開主張，不合併兩輪樣本','新版漏答修復與嚴格品質分開判讀，不合併各輪樣本')
    b=b.replace('適用範圍：本次模型、工具、預算與預先固定的挑戰情境組合','下表為原75案貢獻，v2多輪補測未支持整體品質優勢')
    b=b.replace("txt(s,'[11] 本研究2026/12/17四類補測，12名新客戶、18配對任務、36次執行'","txt(s,'[11–12] 四類補測及多輪預算修正，原始紀錄、方案與逐題評分分開保留'")
    (BUILD/'build.mjs').write_text(b,encoding='utf-8');shutil.copyfile(oldbuild/'chart_sources.py',BUILD/'chart_sources.py')
    node=Path('C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1215-218-0_26.1215.218.0_x64__3k8sg7r9htsxt/dependencies/node/bin/node.exe')
    subprocess.run([str(node),'--check',str(BUILD/'build.mjs')],check=True)
    render=(oldbuild/'render_powerpoint.ps1').read_text(encoding='utf-8').replace('work\\final-deck-20261217','work\\final-deck-budget-v2-20261217').replace('outputs\\final_presentation_20261217','outputs\\final_presentation_budget_v2_20261217').replace('CreditGuard_期末實測成果_20261217_v2','CreditGuard_期末實測成果_20261217_budget_v2_REVIEW3')
    (BUILD/'render_powerpoint.ps1').write_text(render,encoding='utf-8-sig')
    (OUT/'material_status.json').write_text(json.dumps({'status':'drafts_prepared','requires_visual_review':True,'report':str(OUT/'CreditGuard_Final_Report_BudgetV2_20261217_REVIEW.docx')},ensure_ascii=False,indent=2),encoding='utf-8')
    print('Updated report and presentation authoring drafts prepared; visual review required.')

if __name__=='__main__':main()
