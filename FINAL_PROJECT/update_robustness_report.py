"""Extend a copy of the existing 75-case final report with actual robustness data."""
import csv
import hashlib
import json
from datetime import datetime
from pathlib import Path
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from update_final_doc import replace_text,replace_cell

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs/robustness_20261217'
SOURCE=ROOT/'outputs/react_expanded_20261215/CreditGuard_Final_Report_Expanded_20261215.docx'
DEST=OUT/'CreditGuard_Final_Report_Robustness_20261217.docx'
ORDER=['paraphrase','multi_question','multi_turn','compound']
NAMES={'paraphrase':'不同問法','multi_question':'一次多題','multi_turn':'三輪追問','compound':'未見複合異常'}


def read_csv(name):
    with (OUT/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))


def main():
    audit=json.loads((OUT/'audit.json').read_text(encoding='utf-8'));assert audit['executions']==36
    family=read_csv('family_summary.csv');macro={r['mode']:r for r in read_csv('equal_family_macro.csv')}
    episodes=read_csv('episode_scores.csv');diagnostics=read_csv('answer_diagnostics.csv')
    protocol=json.loads((OUT/'preregistration.json').read_text(encoding='utf-8'))
    doc=Document(SOURCE);digest=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    anchor=next(p for p in doc.paragraphs if p.style.name=='Heading 1' and p.text=='14. 結論')
    for p in list(doc.paragraphs):
        if p.text=='14. 結論':
            if p.style.name=='Heading 1':replace_text(p,'15. 結論')
            else:
                replace_text(p,'14. 多問題與追問能力補測')
                extra=doc.add_paragraph('15. 結論',p.style);p._p.addnext(extra._p)
        elif p.text.startswith('期末已完成改善版HGB預測器'):
            replace_text(p,p.text+' 另以12名新客戶、18組配對任務執行36次探索性補測，評估不同問法、一次多題、三輪追問與未見複合異常，不併入75案主檢定。兩組皆未出現整項任務只答1–2題，但CreditGuard有一段三輪對話因共用9步預算耗盡而漏答3題；因此不能宣稱完全避免漏答。')
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    if p.text=='2026 年 12 月 16 日':replace_text(p,'2026 年 12 月 17 日')
    def para(text,style='Normal'):
        p=doc.add_paragraph(text,style);anchor._p.addprevious(p._p);return p
    def table(headers,rows,widths):
        t=doc.add_table(rows=1,cols=len(headers));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
        for i,h in enumerate(headers):t.rows[0].cells[i].text=h;t.columns[i].width=Inches(widths[i])
        for row in rows:
            for cell,v in zip(t.add_row().cells,row):cell.text=str(v)
        for ri,row in enumerate(t.rows):
            pr=row._tr.get_or_add_trPr();pr.append(OxmlElement('w:cantSplit'))
            if ri==0:pr.append(OxmlElement('w:tblHeader'))
            for i,cell in enumerate(row.cells):
                cell.width=Inches(widths[i]);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
                prop=cell._tc.get_or_add_tcPr();fill=OxmlElement('w:shd');fill.set(qn('w:fill'),'17365D' if ri==0 else ('F4F7FA' if ri%2 else 'FFFFFF'));prop.append(fill)
                borders=OxmlElement('w:tcBorders')
                for side in ('top','bottom','left','right'):
                    b=OxmlElement('w:'+side);b.set(qn('w:val'),'single');b.set(qn('w:sz'),'4');b.set(qn('w:color'),'D9D9D9');borders.append(b)
                prop.append(borders)
                for p in cell.paragraphs:
                    p.paragraph_format.space_after=Pt(3);p.paragraph_format.keep_with_next=ri==0
                    for run in p.runs:
                        run.font.name='Microsoft JhengHei';run._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'Microsoft JhengHei');run.font.size=Pt(9);run.bold=ri==0
                        if ri==0:run.font.color.rgb=RGBColor(255,255,255)
        anchor._p.addprevious(t._tbl);para('');return t
    def caption(text):
        p=para(text,'Caption Custom');p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.keep_with_next=True
    def figure(name,text):
        p=para('');p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.keep_with_next=True;p.add_run().add_picture(str(OUT/name),width=Inches(6.45))
        p=para(text,'Caption Custom');p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    heading=para('14. 多問題與追問能力補測','Heading 1');heading.paragraph_format.page_break_before=True
    para('14.1 問題與受控設計','Heading 2')
    para('原75案驗證政策與證據完整性，尚未直接測試「是否只能回答一兩題」。本次使用另外12名客戶，排除先前105名Agent測試客戶；兩組各18個任務、共36次執行，每組120個要求回答的子問題。不同問法重複同客戶，不能算新增獨立樣本；本輪為探索性補測，不合併原75案，也不另作確認性顯著性主張。')
    table(['測試類型','每組設計','檢查重點'],[
        ['不同問法','3人各3種中文改寫，共9任務、54題','題意不變，改寫與排列題目，題號對應意義打散'],
        ['一次多題','3人各8題，共3任務、24題','是否逐題回覆，避免只完成前幾項'],
        ['三輪追問','3人，逐輪1＋2＋3題，共18題','後輪才揭露問題，保留工具觀察，共用預算'],
        ['未見複合異常','3人各8題，共3任務、24題','先前未見代碼組合及DATA＋INJECTION優先順序']],
        [1.1,2.45,2.9])
    para('兩組沿用相同Gemini 3.1 Flash-Lite、HGB／RF、工具計算、原訓練示例與temperature=0，單次輸出上限700token。每個單輪任務或整段三輪對話共用9行動、9生成請求與40000回傳token停止門檻，追問不重設。共同介面增加answers陣列；CreditGuard只沿用原核心證據驗證，逐題答案由LLM產生並原樣保留，沒有新增問題覆蓋守門或自動補答案。')
    para('新複合組合為'+ '、'.join('+'.join(c) for c in protocol['novel_combinations'])+'，與先前105案問題代碼組合比對確認未見。這只涵蓋所選新組合，不是所有未知異常。')
    para('14.2 完成、遺漏與只答少數題的定義','Heading 2')
    para('嚴格逐題完成要求數值／狀態正確、必要工具已執行，以及逐題evidence欄位列全。遺漏指沒有對應id的非空答案。錯答、證據不足及引用未列全另列，不能一律稱作漏答。資料異常或注入時，明確標示blocked、說明unsafe_input且有檢查證據，可以算完成不適用的數值問題。')
    para('「只答1–2題」以整個任務或整段三輪對話計算；各任務要求6或8題，若總共只有1–2個非空對應答案才計入。三輪對話的第一輪本來只有1題，第二輪本來只有2題，不能據此判定能力受限。')
    para('14.3 四類完成率與遺漏率','Heading 2')
    rows=[]
    for f in ORDER:
        a=next(r for r in family if r['mode']=='react' and r['family']==f);b=next(r for r in family if r['mode']=='creditguard' and r['family']==f)
        rows.append([NAMES[f]+f'（{a["questions"]}題）',f'{a["correct_questions"]}/{a["questions"]}\n{float(a["question_completion_rate"]):.1%}',f'{b["correct_questions"]}/{b["questions"]}\n{float(b["question_completion_rate"]):.1%}',f'{a["omitted_questions"]}/{a["questions"]}',f'{b["omitted_questions"]}/{b["questions"]}'])
    caption('表14-1　每組逐題嚴格完成與遺漏；各類僅3名獨立客戶')
    table(['類型／每組題數','ReAct完成','CG完成','ReAct遺漏','CG遺漏'],rows,[2.05,1.1,1.1,1.1,1.1])
    figure('question_coverage.png','圖14-1　不同問法與任務型態的描述性完成／遺漏結果')
    rows=[]
    for mode in ('react','creditguard'):
        g=[r for r in episodes if r['mode']==mode]
        rows.append([mode,str(sum(int(r['addressed']) for r in g))+'/120',str(sum(r['all_complete']=='True' for r in g))+'/18',str(sum(r['only_one_or_two']=='True' for r in g))+'/18',str(sum(r['budget_incomplete']=='True' for r in g))+'/18'])
    caption('表14-2　整個任務的回答覆蓋、嚴格全題完成與預算未完成')
    table(['流程','非空回覆題數','嚴格全題完成','只答1–2題','預算／未完成'],rows,[1.25,1.3,1.3,1.3,1.3])
    totals={m:{'answered':sum(int(r['addressed']) for r in episodes if r['mode']==m),
               'only12':sum(r['only_one_or_two']=='True' for r in episodes if r['mode']==m)} for m in ('react','creditguard')}
    if all(v['answered']==120 and v['only12']==0 for v in totals.values()):
        para('本輪兩組均有120/120個非空對應回覆，沒有觀察到漏答或整個任務只回答1–2題。這支持本次介面與預算下的回答覆蓋，但不能宣稱永遠不漏答；嚴格完成仍可能因答案內容、工具證據或引用未列全而未通過。')
    else:
        para(f'本輪非空回覆為ReAct {totals["react"]["answered"]}/120、CreditGuard {totals["creditguard"]["answered"]}/120；整段任務只答1–2題分別{totals["react"]["only12"]}/18與{totals["creditguard"]["only12"]}/18。需依遺漏、答錯與未完成原因分開解讀，不能只看回覆長度。')
    para('14.4 成本與答案診斷','Heading 2')
    rows=[]
    for mode in ('react','creditguard'):
        x=macro[mode]
        rows.append([mode,f'{float(x["question_completion_rate"]):.1%}',f'{float(x["omission_rate"]):.1%}',f'{float(x["avg_tools"]):.2f}',f'{float(x["avg_tokens"]):,.0f}',f'{float(x["avg_active_seconds"]):.2f}'])
    caption('表14-3　四類等權平均；成本單位為任務或整段對話')
    table(['流程','嚴格完成','遺漏','工具','回傳token','非節流秒'],rows,[1.2,1.05,.85,.85,1.25,1.25])
    para('每類先計平均，再對四類等權平均，避免不同問法的重複任務取得較高權重。回傳token是供應商usage，未估未回報的失敗用量，不換算假設美元費率；耗時含API往返及重試、扣除刻意節流。新任務成本與原75案成本分開，不能將不同分母直接混合。')
    rows=[]
    for mode in ('react','creditguard'):
        g=[r for r in diagnostics if r['mode']==mode]
        rows.append([mode,f'{sum(r["content_correct"]=="True" for r in g)}/120',f'{sum(r["citation_only_failure"]=="True" for r in g)}/120',f'{sum(r["semantic_core_correct"]=="True" for r in g)}/120'])
    table(['補充拆解','欄位與內容合約','僅引用未列全','語義核心正確'],rows,[1.2,1.75,1.75,1.75])
    para('上述拆解在檢查第一筆回覆後加入，作為描述性診斷；預先凍結的嚴格主要評分保持不變。內容正確但引用未列全者，不能說成只回答一兩題。')
    para('語義核心檢查在全輪結果完成後補充，只辨識referral／decision同義鍵，以及問題已指定帳單且工具也實測帳單時省略group標籤。這不改原始答案或主要嚴格分數，也不作確認性推論；格式契約不符不能全解讀為信用判斷錯誤。')
    para('多輪失敗G008：第1輪缺sensitivity而結案被拒，補測後第7步才結案；第8步答第2輪，第9步做第3輪的group_test，沒有剩餘finish步數，最後3題未回覆。原驗證器檢查每輪核心報告，不檢查逐題answers的一致性；G005逐題issues仍漏BORDERLINE，G010最敏感欄位仍有答錯。這些結果不能支持已全面解決多輪漏答。')
    para('後續方向為保留最終回覆步數、分階段驗證，以及預算不足時明示已答／未完成清單。本輪保持原Agent機制，沒有加入修補後再混算結果。')
    para('14.5 研究界線與重現資料','Heading 2')
    para('本輪只有12名獨立客戶，每種問法單次執行，結果只支持此受控、結構化問題介面的觀察。即使沒有出現只答一兩題，也不代表永遠不漏答；固定700輸出token與整段9步預算也可能限制更長的對話。尚未測一般自由聊天、長期記憶、跨領域、專家評分、公平與隱私。')
    para(f'稽核：{audit["provider_action_parameter_matches"]}次行動可追溯至供應商輸出；{audit["accepted_creditguard_answer_lists_preserved_unchanged"]}次CreditGuard接受結案的answers均與原提案完全相同。程式／模型／輸入雜湊及原驗證重播通過。token門檻超額紀錄數為{len(audit["reported_token_threshold_overshoots"])}，若存在則依audit.json逐案揭露；不刪除未完成紀錄。')
    para('資料位於outputs/robustness_20261217：preregistration.json、frozen_manifest.json、question_scores.csv、episode_scores.csv、family_summary.csv、turn_scores.csv、answer_diagnostics.csv、audit.json及36份runs。原75案與原報告保留，兩輪評分定義分開。')
    # A scoped conclusion addition keeps original confirmatory statement intact.
    p=doc.add_paragraph('探索性多問題補測中，ReAct回覆120/120題，CreditGuard回覆117/120題；兩組皆未出現整項任務只答1–2題，但CreditGuard有一段三輪對話因共用9步預算耗盡而漏答3題。四類等權嚴格完成率為60.0%與65.5%，CreditGuard平均token增加約4.7%。嚴格完成包含格式與證據引用要求，未通過不全是漏答或信用判斷錯誤。這12名新客戶僅支持探索性描述，不能據此宣稱全面優於ReAct或完全避免漏答。', 'Normal')
    end=next(q for q in doc.paragraphs if q.text.startswith('本研究由期中單次違約預測延伸至受控自主分析。'))
    end._p.addnext(p._p)
    doc.save(DEST);assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==digest
    (OUT/'document_build_audit.json').write_text(json.dumps({'source':str(SOURCE),'source_sha256':digest,'source_unchanged':True,'updated':str(DEST),'new_chapter':14,'conclusion_chapter':15},ensure_ascii=False,indent=2),encoding='utf-8')
    print(str(DEST))


if __name__=='__main__':main()
