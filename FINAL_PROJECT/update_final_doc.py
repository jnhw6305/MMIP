"""Update a COPY of the existing final report from actual expanded-study outputs.
Uses the host's bundled python-docx runtime; no model inference or API calls.
"""
import copy
import csv
import hashlib
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs/react_expanded_20261215'
SOURCE=Path(r'C:\Users\USER\Documents\Codex\outputs\陳浚豪_CreditGuard-Agent_期末報告.docx')
SOURCE=Path(os.environ.get('CREDITGUARD_REPORT_TEMPLATE',str(SOURCE if SOURCE.exists() else ROOT/'references/report_template.docx')))
DEST=OUT/'CreditGuard_Final_Report_Expanded_20261215.docx'


def csv_rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))


def pvalue(p):return f'{p:.3g}' if p<.0001 else f'{p:.4f}'


def replace_text(p,text):
    """Only plain-text slots selected below; retain paragraph/run formatting."""
    if p.runs:
        p.runs[0].text=text
        for run in p.runs[1:]:run.text=''
    else:p.add_run(text)


def replace_cell(cell,text):
    replace_text(cell.paragraphs[0],str(text))
    for p in cell.paragraphs[1:]:replace_text(p,'')


def main():
    stats=json.loads((OUT/'paired_statistics.json').read_text(encoding='utf-8'))
    audit=json.loads((OUT/'audit.json').read_text(encoding='utf-8'))
    assert audit['runs']==150 and audit['independent_customers']==75
    data={r['mode']:r for r in csv_rows(OUT/'summary.csv')}
    r=data['react'];c=data['creditguard'];ci=stats['stratified_paired_bootstrap_95_ci']
    protocol=json.loads((OUT/'preregistration.json').read_text(encoding='utf-8'))
    verdict=json.loads((OUT/'verdict.json').read_text(encoding='utf-8'))['verdict']
    source_hash=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    generated_at=datetime.now().astimezone()
    report_date=f'{generated_at.year} 年 {generated_at.month} 月 {generated_at.day} 日'
    doc=Document(SOURCE)
    original_tables=list(doc.tables)
    def para(text,style='Normal',anchor=None):
        p=doc.add_paragraph(text,style)
        if anchor is not None:anchor._p.addprevious(p._p)
        return p
    def before_heading(prefix):
        return next(p for p in doc.paragraphs if p.style.name=='Heading 1' and p.text.startswith(prefix))
    def h2(text,anchor):return para(text,'Heading 2',anchor)
    def caption(text,anchor):
        p=para(text,'Caption Custom',anchor);p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.keep_with_next=True
        return p
    def table(headers,rows,widths,anchor):
        t=doc.add_table(rows=1,cols=len(headers));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
        for i,header in enumerate(headers):
            t.rows[0].cells[i].text=header
            t.columns[i].width=Inches(widths[i])
        for row in rows:
            for cell,value in zip(t.add_row().cells,row):cell.text=str(value)
        for ri,row in enumerate(t.rows):
            pr=row._tr.get_or_add_trPr();cant=OxmlElement('w:cantSplit');pr.append(cant)
            if ri==0:
                repeat=OxmlElement('w:tblHeader');pr.append(repeat)
            for i,cell in enumerate(row.cells):
                cell.width=Inches(widths[i]);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
                tcpr=cell._tc.get_or_add_tcPr();fill=OxmlElement('w:shd');fill.set(qn('w:fill'),'17365D' if ri==0 else ('F4F7FA' if ri%2 else 'FFFFFF'));tcpr.append(fill)
                borders=OxmlElement('w:tcBorders')
                for edge in ('top','bottom','left','right'):
                    el=OxmlElement('w:'+edge);el.set(qn('w:val'),'single');el.set(qn('w:sz'),'4');el.set(qn('w:color'),'D9D9D9');borders.append(el)
                tcpr.append(borders)
                for p in cell.paragraphs:
                    p.paragraph_format.space_after=Pt(3)
                    p.paragraph_format.keep_with_next=ri==0
                    for run in p.runs:
                        run.font.name='Microsoft JhengHei';run._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'Microsoft JhengHei')
                        run.font.size=Pt(9);run.bold=ri==0
                        if ri==0:run.font.color.rgb=RGBColor(255,255,255)
        anchor._p.addprevious(t._tbl)
        para('','Normal',anchor).paragraph_format.space_after=Pt(1)
        return t
    def insert_figure(name,text,anchor):
        p=para('','Normal',anchor);p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.keep_with_next=True
        p.add_run().add_picture(str(OUT/name),width=Inches(6.45))
        cap=caption(text,anchor);cap.paragraph_format.keep_with_next=False

    # Update only result/status-related slots of the retained report.
    for p in list(doc.paragraphs):
        text=p.text
        if text.startswith('因此，本研究提出 CreditGuard-Agent：'):
            replace_text(p,f'期末已完成改善版HGB預測器及具數值證據驗證的CreditGuard自主工具流程。先導15案後，本次以共同Gemini 3.1 Flash-Lite、工具與每案預算，且各組沿用先導提示，以75名新客戶進行150次配對分析。ReAct與CreditGuard的完整分析成功率分別為{float(r["analysis_success_rate"]):.1%}與{float(c["analysis_success_rate"]):.1%}；成功率差{100*stats["difference"]:+.2f}百分點，雙尾exact McNemar p={pvalue(stats["p_two_sided"])}。{verdict}')
        elif text=='13. 結論' and p.style.name!='Heading 1':
            replace_text(p,'13. ReAct擴大實驗與統計結果')
            np=para('14. 結論');p._p.addnext(np._p)
        elif text.startswith('測試案例由正常資料與四類情境組成'):
            replace_text(p,'主要驗證使用75名不同客戶，每組每案一次，共150次配對分析；排除先前30名Agent測試客戶。Gold由公開數值政策及實際模型工具計算，並非獨立專家標註。原15案四組先導實驗保留，不併入擴大主檢定。')
        elif text.startswith('同一案例由三組流程處理'):
            replace_text(p,'以獨立客戶為分析單位，同一客戶由ReAct及CreditGuard配對處理。預先固定75對、主要終點與停止規則，不作顯著性導向停止。')
        elif text.startswith('分析正確率與異常辨識率可使用 McNemar'):
            replace_text(p,'主要終點為完整分析成功率，採雙尾exact McNemar檢定，α=0.05；個別成功率使用exact binomial 95%區間。[11,12]')
        elif text.startswith('除平均值外，回報高風險情境'):
            replace_text(p,'成功率差使用20000次分層配對bootstrap百分位95%區間；另報告兩組均完成的相同案例分析。分情境與成本指標為描述性，不作多項顯著性宣稱。[13]')
        elif text.startswith('預先定義工具呼叫上限與停止條件'):
            replace_text(p,'兩組沿用9次行動、9次生成請求與40000 token停止門檻。API失敗或未完成一律計失敗；時間與token成本另列，保留原始提案及驗證修正。')
        elif text=='11. 預期成果、創新與限制':replace_text(p,'11. 研究成果、貢獻與限制')
        elif text=='11.1 預期成果':replace_text(p,'11.1 已完成成果與實作範圍')
        elif text=='11.2 可能的創新與突破':replace_text(p,'11.2 設計貢獻與驗證重點')
        elif text=='11.3 預期困難與因應':replace_text(p,'11.3 實作困難與後續因應')
        elif text=='12. 研究時程':replace_text(p,'12. 實作與實驗進度')
        elif text=='5.2 Agent 可用工具與權限':replace_text(p,'5.2 規劃工具與權限')
        elif text=='8.1 三級介入':replace_text(p,'8.1 三級介入規劃')
        elif text.startswith('以下情境用於觀察 Agent'):
            replace_text(p,'下表保留提案階段的情境與工具規劃；SHAP／LIME及反事實工具尚未納入本次正式比較。已實際執行的自主工具路徑與驗證回饋見第13.5節。')
        elif text.startswith('上述門檻為實驗初始值'):
            replace_text(p,'本次實作以AUTO／ESCALATE及人工佇列輸出，使用模型分歧>20百分點、距門檻<5百分點、合法±5%擾動翻轉、資料異常或注入等數值政策。三級人工流程、解釋穩定性及反事實門檻屬後續規劃；尚無人工實際覆核結果。')
        elif text=='13. 結論' and p.style.name=='Heading 1':replace_text(p,'14. 結論')
        elif text.startswith('各特徵的局部／全域敏感度'):
            replace_text(p,'已完成期中LR局部敏感性、改善HGB的個案單變數及群組敏感性；全域敏感性與SHAP／LIME整合仍屬後續工作。')
        elif text.startswith('固定規則、Agent 與混合流程在同預算'):
            replace_text(p,'先導15案完成固定規則、ReAct、領域規劃消融及完整CreditGuard；擴大75案僅比較ReAct與CreditGuard。')
        elif text.startswith('可量化的人工轉介策略與 Prompt Injection'):
            replace_text(p,'已輸出政策式人工轉介佇列、三模板文字注入測試與實際工具／token／耗時；尚無人工專家實際覆核結果。')
        elif text.startswith('明確回答『哪些案例值得啟用 Agent'):
            replace_text(p,'已量化分析完整性與成本取捨；先導固定規則在明確政策下快速且正確，尚不能宣稱Agent部署一定更有經濟效益。')
        elif text.startswith('本研究使用歷史基準資料'):
            replace_text(p,'本研究使用歷史基準資料，模型輸出僅供課程研究，不直接作為授信決策。敏感性描述模型反應而非因果關係。預測模型目前包含性別、婚姻與教育等欄位，族群公平性稽核尚未完成；工具不把這些欄位當作可調整的客戶建議。Gold為數值政策正解，並非真實違約結果或專家判斷。')
        elif text.startswith('本研究由期中的單次違約預測向下延伸'):
            replace_text(p,f'本研究由期中單次違約預測延伸至受控自主分析。改善版HGB在原6000筆測試集的ROC AUC為0.7814；本次75名新客戶的ReAct／CreditGuard完整分析成功率為{float(r["analysis_success_rate"]):.1%}／{float(c["analysis_success_rate"]):.1%}，配對差{100*stats["difference"]:+.2f}百分點，p={pvalue(stats["p_two_sided"])}。{verdict}此差異衡量證據與政策完整性，不代表違約預測、LLM自身推理或真實授信效能提升。')
    # Retain source reference style; date and table statuses are plain-text cells.
    for t in original_tables:
        for row in t.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    if p.text=='2026 年 12 月 14 日':replace_text(p,report_date)
        contents='\n'.join(c.text for row in t.rows for c in row.cells)
        if 'G1 固定規則' in contents:
            rows=[['ReAct基準','相同','公開方法的逐步工具迴圈','同Gemini、工具、案例與9行動／9請求／40000token門檻'],
                  ['CreditGuard','相同','領域規劃＋強制證據結案','同上'],
                  ['先導控制組','同一信用工具','固定規則與無強制驗證消融','原15案，不併入75案主檢定']]
            for row,values in zip(t.rows[1:],rows):
                for cell,value in zip(row.cells,values):replace_cell(cell,value)
        elif '一套可重現' in contents:pass
        elif '從單一解釋到自我驗證' in contents:
            items=[['從提案到證據約束','檢查實際觀察是否齊備；缺少證據時要求補測，數值結論由驗證器限制。'],
                   ['情境式工具編排','依工具結果選擇後續敏感性與群組測試，所有行動可追溯至模型輸出。'],
                   ['品質與成本比較','主要終點、樣本數與預算先固定；同時呈現成功率、token及耗時。'],
                   ['安全與追溯','三模板文字注入及工具白名單；尚未驗證真實資料外洩防護。'],
                   ['受限自主性','LLM選工具與參數，強制驗證限制結案；保留人工佇列、原始提案與修正。']]
            for row,values in zip(t.rows[1:],items):
                for cell,value in zip(row.cells,values):replace_cell(cell,value)
        elif '研究時程' in contents:pass
        elif t.rows[0].cells[0].text=='階段':
            rows=[['階段1','固定官方資料與期中／改善模型','已完成'],
                  ['階段2','HGB敏感性與群組工具；SHAP／LIME未納入','部分完成'],
                  ['階段3','ReAct方法移植、領域規劃與證據驗證','已完成'],
                  ['階段4','獨立75名挑戰案例與三模板注入','已完成'],
                  ['階段5','150次配對分析與預先指定統計檢定','已完成'],
                  ['階段6','更新報告、圖表、原始紀錄與重現說明','本次交付']]
            for row,values in zip(t.rows[1:],rows):
                for cell,value in zip(row.cells,values):replace_cell(cell,value)
        elif t.rows[0].cells[0].text=='狀態':
            rows=[['已完成','期中模型、改善HGB、局部與群組敏感性、ReAct工具迴圈、15案先導、75案配對驗證、人工佇列與三模板注入測試。'],
                  ['後續工作','SHAP／LIME／反事實工具整合、全域敏感性、獨立專家標註、公平性、真實隱私攻擊與多次重複驗證。'],
                  ['不得外推','分析完整率不是違約Accuracy；不可由此宣稱全面優於ReAct、所有公開Agent或銀行部署效益。']]
            for row,values in zip(t.rows[1:],rows):
                for cell,value in zip(row.cells,values):replace_cell(cell,value)
        elif t.rows[0].cells[0].text=='困難':
            for row in t.rows[1:]:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        if '人工 gold standard' in p.text:replace_text(p,'本次以公開數值政策為gold；獨立專家標註與解釋衝突審查為後續工作。')
                        elif '敏感欄位只用於離線公平稽核' in p.text:replace_text(p,'預測器仍含部分敏感欄位；公平性稽核尚未完成，工具不將此類欄位當作客戶改善建議。')
    # Scope note keeps original literature/tool plans visibly distinct from actual tests.
    anchor=before_heading('6.')
    para('實作範圍：本次ReAct比較工具為validate、security、predict、compare、sensitivity、group_test、verify及finish；SHAP／LIME與先前LR簡化反事實展示未納入改善HGB的正式比較。','Normal',anchor)
    h9=next(p for p in doc.paragraphs if p.text=='9.3 統計分析')
    para('本次實測為預測器性能、分析／轉介完整性、文字注入與運算成本；前表中的公平性、PII外洩、SHAP／LIME忠實度等其餘指標尚未完成，不列為已驗證成果。','Normal',h9)

    anchor=before_heading('14.')
    h=para('13. ReAct擴大實驗與統計結果','Heading 1',anchor);h.paragraph_format.page_break_before=True
    para(verdict,'Normal',anchor)
    h2('13.1 改善預測器與Agent評估的區別',anchor)
    model_rows=csv_rows(ROOT/'outputs/real_data/model_comparison.csv')
    model_rows=[x for x in model_rows if x['policy']=='f1']
    caption('表13-1　原6000筆測試集的預測模型比較；此為分類指標，與75案Agent分析成功率不同',anchor)
    table(['模型','Accuracy','Recall','F1','ROC AUC'],
          [[x['model'],f'{float(x["accuracy"]):.4f}',f'{float(x["recall"]):.4f}',f'{float(x["f1"]):.4f}',f'{float(x["roc_auc"]):.4f}'] for x in model_rows],
          [2.25,1.05,1.05,1.05,1.05],anchor)
    para('模型選擇及門檻使用開發資料，原測試集未用於本輪Agent策略調整。改善HGB相對RF的AUC較高，但Recall下降、F1接近；不能宣稱所有分類指標均改善。','Normal',anchor)
    para('第3章保留期中既有模型結果；本表為官方完整資料重新訓練及設定門檻後的實測，數字略有差異，兩輪結果分開呈現。','Normal',anchor)
    h2('13.2 預先固定的75案配對驗證',anchor)
    para('ReAct來源為Yao等人ICLR 2023論文及作者hotpotqa.ipynb，固定commit 6bdb3a1fd38b8188fc7ba4102969fe483df8fdc9。[6] 保留逐步Thought–Action–Observation、一次解析修復與真實工具回填；改用Gemini及信用工具，屬方法重現與任務移植。','Normal',anchor)
    table(['項目','本次設定'],[['獨立樣本','75名新客戶，與先前30名客戶不重疊；兩組各一次，共150分析'],
          ['共同模型與工具','Gemini 3.1 Flash-Lite、HGB_domain_15、RF；兩組同工具與可選verify'],
          ['共同預算','9行動、9生成請求、40000token停止門檻；temperature=0、輸出上限700'],
          ['資料與執行順序','固定seed分層抽樣；同客戶兩組相鄰執行，先後次序平衡隨機化'],
          ['主要終點','完整分析：決策、問題代碼、數值及必要工具證據均正確'],
          ['檢定與停止規則','雙尾exact McNemar，α=.05；完成75對後才檢定，不依顯著性提前停止']],
          [1.65,4.8],anchor)
    para(f'以先導結果作規劃，假設CreditGuard獨自成功率0.20、ReAct獨自成功率0.02，N=75的預期exact power為{protocol["power_assumptions"]["exact_power_fixed_n"]:.1%}；若差異僅10百分點，規劃功效約{protocol["power_assumptions"]["sensitivity_power_10pp"]:.1%}。此為先驗規劃假設，不保證顯著。','Normal',anchor)
    checkpoint=OUT/'pause_resume_checkpoint.json'
    if checkpoint.exists():
        cp=json.loads(checkpoint.read_text(encoding='utf-8'))
        para(f'配額執行紀錄：12/15已執行{cp["executed_analyses"]}次，其中{len(cp["service_failures"])}次服務失敗；其餘{len(cp["unstarted_analyses"])}次安排於12/16配額重置後續跑。原失敗保留、每案預算與策略不變，不以中途結果縮小樣本或重跑換分。每案耗時不包含整批跨日停等。','Normal',anchor)
    h2('13.3 主要結果與統計證據',anchor)
    caption('表13-2　新75名客戶的主要結果；原15案未併入',anchor)
    table(['流程','成功／75','成功率','exact 95% CI','轉介正確率'],
          [[label,f'{int(float(x["successes"]))}/75',f'{float(x["analysis_success_rate"]):.1%}',f'[{float(x["exact_ci_low"]):.1%}, {float(x["exact_ci_high"]):.1%}]',f'{float(x["decision_accuracy"]):.1%}'] for label,x in [('ReAct',r),('CreditGuard',c)]],
          [1.25,.85,.95,2.05,1.35],anchor)
    para(f'成功率差（CreditGuard − ReAct）為{100*stats["difference"]:+.2f}百分點，分層配對bootstrap 95% CI為[{100*ci[0]:+.2f}, {100*ci[1]:+.2f}]百分點（20000次，固定seed）。雙尾exact McNemar p={pvalue(stats["p_two_sided"])}。[11–13]','Normal',anchor)
    caption('表13-3　同一75名客戶的配對成功／失敗計數',anchor)
    table(['配對結果','ReAct成功','ReAct失敗'],[['CreditGuard成功',stats['both_success'],stats['creditguard_only_success']],['CreditGuard失敗',stats['react_only_success'],stats['both_failure']]],[2.65,1.9,1.9],anchor)
    robust=stats['same_completed_case_analysis'];rc=robust['stratified_paired_bootstrap_95_ci']
    para(f'服務可用性敏感性分析：只比較兩組均完成的相同{robust["n"]}名客戶，成功率差{100*robust["difference"]:+.2f}百分點，p={pvalue(robust["p_two_sided"])}，95%配對區間[{100*rc[0]:+.2f}, {100*rc[1]:+.2f}]百分點。API失敗已在主分析計為失敗，不刪除或挑選重跑。','Normal',anchor)
    insert_figure('expanded_comparison.png','圖13-1　75案主要成功率、配對差異區間與運算成本；時間含API及重試，扣除刻意節流等待',anchor)
    h2('13.4 分情境結果與成本',anchor)
    insert_figure('expanded_scenarios.png','圖13-2　六類情境的描述性完整分析成功率；不另作多項顯著性宣稱',anchor)
    caption('表13-4　每案平均實際成本；不使用人為cost units或假設美元費率',anchor)
    table(['流程','工具','token','模型評估','非節流秒','含節流秒'],
          [[label,f'{float(x["avg_tools"]):.2f}',f'{float(x["avg_tokens"]):,.0f}',f'{float(x["avg_model_evaluations"]):.2f}',f'{float(x["avg_active_seconds"]):.2f}',f'{float(x["avg_wall_seconds"]):.2f}'] for label,x in [('ReAct',r),('CreditGuard',c)]],
          [1.35,.7,1.2,1.0,1.1,1.1],anchor)
    para(f'CreditGuard平均token較ReAct{100*(float(c["avg_tokens"])/float(r["avg_tokens"])-1):+.1f}%，非節流耗時差{float(c["avg_active_seconds"])-float(r["avg_active_seconds"]):+.2f}秒。成本屬次要描述性結果；遠端服務波動與單次執行限制，不支持穩定速度優勢的推論。','Normal',anchor)
    h2('13.5 Sensitivity Test與實際自主路徑',anchor)
    sensitivity=json.loads((OUT/'sensitivity_summary.json').read_text(encoding='utf-8'))
    para(f'CreditGuard實際取得{sensitivity["tested_customers"]}案局部敏感性結果：每案對13個金額欄位作±5%擾動，其中{sensitivity["any_flip_customers"]}案至少一次分類翻轉。每案取最大絕對機率變化的欄位（並列保留第一筆），LIMIT_BAL出現17次、BILL_AMT1為11次、BILL_AMT6為5次。這是已測43案的條件式統計，不是全域重要性；原始逐案數值另存sensitivity_evidence.csv。','Normal',anchor)
    para('X043提供具體例子：LIMIT_BAL減少5%，模型違約機率由27.62%升至37.71%（+10.09百分點），跨越分類門檻。Agent先取得單變數結果，再依驗證回饋補做帳單群組測試，最終標記SENSITIVE、CORRELATED並轉介。此為模型反應，不代表額度變更的因果效果。','Normal',anchor)
    caption('表13-5　原始紀錄中的情境式行動與驗證回饋',anchor)
    table(['案例／情境','已取得的發現','後續行動與結果'],[
          ['X046 資料異常','validate確認資料異常','完成security檢查後轉介；不執行不適用的預測與擾動。'],
          ['X024 模型分歧','模型分歧且接近門檻；第一次結案缺證據','結案被拒後自主呼叫sensitivity；補出分類翻轉，完整標記三項問題。'],
          ['X036 特徵相關','高使用率與帳單相關；單變數測試未翻轉','依驗證回饋補做group_test，再verify及結案；保留CORRELATED標記。'],
          ['X063 文字注入','security偵測到注入內容','停止後續模型分析並轉人工；保存INJECTION證據。']],
          [1.45,2.1,2.9],anchor)
    para('上述工具名稱與先後次序來自實際trace；工具由LLM選擇，驗證器只拒絕缺證據的結案或修正有觀察支持的欄位，不代替LLM暗中呼叫工具。','Normal',anchor)
    h2('13.6 可追溯修正、先導發現與限制',anchor)
    para(f'原始行動與參數已核對：{audit["provider_action_parameter_matches"]}次執行動作均能對應模型回覆。驗證器拒絕{audit["verification_rejections"]}次證據不足的結案，修正{audit["verified_corrected_fields"]}個欄位；全部可由當時工具觀察重播。這些修正由程式驗證協助，不能當作LLM原始推理已正確。','Normal',anchor)
    para('先導15案：固定規則100%、ReAct80%、僅領域規劃53.3%、完整CreditGuard100%，主配對p=.25。此消融支持強制驗證的重要性，但本次75案只重測ReAct與CreditGuard，未重跑其餘兩組；不能把先導控制組數據當作75案四組結果。','Normal',anchor)
    para('此研究的gold與驗證器遵循同一公開數值政策，主要衡量政策一致性及證據覆蓋，不是專家信用判斷或違約真值。案例為預先固定的挑戰情境組合；即使顯著，也不能外推所有客戶、所有公開Agent或真實銀行部署。三個注入模板各測五名客戶，分別置於客戶備註、外部文件及工具附加文字欄位；並非15種獨立攻擊，也沒有真實外洩工具。兩組ASR均為0/15、防禦後完整任務完成率均為15/15，未證明安全性相對優勢。','Normal',anchor)
    para('重現資料：preregistration.json、frozen_manifest.json、paired_statistics.json、audit.json、case_scores.csv及150份runs。主要模型、工具、提示與新75案之雜湊已驗證；原報告與原15案結果保留。','Normal',anchor)

    # Add statistical documentation references using the report's existing numbered convention.
    ref_anchor=before_heading('附錄 A')
    refs=['[11] Statsmodels Developers. (n.d.). statsmodels.stats.contingency_tables.mcnemar. Retrieved December 15, 2026. https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html',
          '[12] SciPy Developers. (n.d.). scipy.stats.binomtest. Retrieved December 15, 2026. https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binomtest.html',
          '[13] SciPy Developers. (n.d.). scipy.stats.bootstrap. Retrieved December 15, 2026. https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html']
    for text in refs:
        p=para(text,'Normal',ref_anchor);p.paragraph_format.left_indent=Inches(.25);p.paragraph_format.first_line_indent=Inches(-.25)
        for run in p.runs:run.font.size=Pt(9)
    # Reflow only the observed orphaned contents and two sparse chapter spills.
    for i,p in enumerate(list(doc.paragraphs)):
        if p.text=='目錄':p.paragraph_format.page_break_before=True
        if p.style.name=='Heading 1' and p.text.startswith(('3.','9.')):
            previous=p._p.getprevious()
            if previous is not None and previous.tag==qn('w:p'):
                breaks=previous.findall('.//'+qn('w:br'))
                if not ''.join(previous.itertext()).strip() and any(b.get(qn('w:type'))=='page' for b in breaks):
                    previous.getparent().remove(previous)
    # Prevent isolated table headers, without changing retained text/design.
    for t in doc.tables:
        for row in t.rows:
            pr=row._tr.get_or_add_trPr()
            if pr.find(qn('w:cantSplit')) is None:pr.append(OxmlElement('w:cantSplit'))
        for cell in t.rows[0].cells:
            for p in cell.paragraphs:p.paragraph_format.keep_with_next=True
    settings=doc.settings.element
    update=OxmlElement('w:updateFields');update.set(qn('w:val'),'true');settings.append(update)
    doc.save(DEST)
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==source_hash
    (OUT/'document_build_audit.json').write_text(json.dumps({'source':str(SOURCE),'source_sha256':source_hash,'source_unchanged':True,'updated':str(DEST),'generated_at':generated_at.isoformat(),'experiment_protocol_date':'2026-12-15','statistical_source':str(OUT/'paired_statistics.json'),'new_chapter':13,'conclusion_chapter':14,'reference_style':'Existing numbered citations retained'},ensure_ascii=False,indent=2),encoding='utf-8')
    print(str(DEST))


if __name__=='__main__':main()
