"""Offline editorial update: original75 frozen study is the main evidence."""
import copy
import csv
import hashlib
import json
from pathlib import Path
import re
import shutil
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from update_final_doc import replace_text

ROOT=Path(__file__).resolve().parent;WS=ROOT.parent
DATA=ROOT/'outputs/react_expanded_20261215'
OUT=ROOT/'outputs/final_75_main_20261217'
BUILD=WS/'work/final-deck-75-main-20261217'
PUB=WS/'outputs/final_presentation_75_main_20261217'
RUNTIME=Path('C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1215-218-0_26.1215.218.0_x64__3k8sg7r9htsxt/dependencies')

def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def rows(path):
    with path.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def dump(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')

def main():
    for p in [OUT,BUILD,PUB]:p.mkdir(parents=True,exist_ok=True)
    stats=read(DATA/'paired_statistics.json');audit=read(DATA/'audit.json');s={v['mode']:v for v in rows(DATA/'summary.csv')}
    assert stats['n']==75 and stats['creditguard_only_success']==20 and stats['react_only_success']==1
    assert int(s['react']['successes'])==54 and int(s['creditguard']['successes'])==73
    # Verify preserved study inputs, without an API or model execution.
    manifest=read(DATA/'frozen_manifest.json')
    for name,digest in manifest['code_sha256'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
    dump(OUT/'source_receipt.json',{'main_study':str(DATA),'frozen_code_verified':True,'api_requests_in_editorial_update':0,
        'original_stats':stats,'original_audit':audit,'scope':'Original75 version only; subsequent versions separate; no resumed v4 study.',
        'source_hashes':{n:hashlib.sha256((DATA/n).read_bytes()).hexdigest() for n in ['summary.csv','paired_statistics.json','scenario_breakdown.csv','audit.json','sensitivity_summary.json']}})
    doc=Document(ROOT/'outputs/answer_v3_20261217/CreditGuard_Final_Report_AnswerV3_20261217.docx')
    changes={
      '本報告延伸期中 CreditGuard-TS 成果，聚焦於可驗證、可控管且可追溯的 AI Agent 信用風險分析流程。':'以原75案固定版本的配對實測為主要成果；新版測試獨立列為補充，不合併樣本或宣稱全面優勝。',
      '13. ReAct擴大實驗與統計結果':'13. 主要實測：75案ReAct配對比較',
      '14. 多問題與追問能力補測':'14. 補充測試：多問題與追問能力',
      '15. 多輪預算修正與重新比較':'15. 補充測試：多輪預算修正',
      '16. v3逐題答案與證據編譯實測':'16. 補充測試：逐題答案與證據編譯',
      '17. 結論':'17. 結論：分析完整性的優勢與成本'}
    for p in doc.paragraphs:
        if p.text in changes:replace_text(p,changes[p.text])
        if p.text.startswith('期末已完成改善版HGB預測器及具數值證據驗證的CreditGuard自主工具流程。'):
            replace_text(p,'本報告以原75案固定版本的實測為主要成果。兩組使用相同Gemini 3.1 Flash-Lite、信用模型與工具、兩個訓練示例，以及9行動／9生成請求／40000token停止門檻；各組沿用預先凍結的提示。完整分析成功要求決策、問題代碼、機率及必要證據全部正確。ReAct為54/75（72.0%），CreditGuard為73/75（97.3%），差25.33個百分點；雙尾exact McNemar p=0.00002098，95%分層配對bootstrap區間為17.33至33.33個百分點。CreditGuard平均token增加13.2%，兩組轉介正確率同為97.3%。這支持特定挑戰集下系統交付完整性改善，包含程式驗證的作用，不代表違約預測Accuracy或LLM本身推理提升。後續v2、v3及v3.1分開列為補充；v3.1僅6名新客戶、p=0.0625，同編譯層ReAct離線控制可追平。v4大規模方案已停止，本次僅整理既有證據，不增加API實驗。[6,14–16]')
    # One front-loaded evidence summary, preserving the existing report body/styles.
    anchor=next(p for p in doc.paragraphs if p.text=='1. 研究背景與動機' and p.style.name.startswith('Heading'))
    def para(text,style=None,before=anchor):return before.insert_paragraph_before(text,style)
    def table(headers,values,widths,before=anchor):
        t=doc.add_table(rows=1,cols=len(headers));t.autofit=False
        for i,h in enumerate(headers):t.rows[0].cells[i].text=h;t.columns[i].width=Inches(widths[i])
        for row in values:
            for c,v in zip(t.add_row().cells,row):c.text=str(v)
        for ri,row in enumerate(t.rows):
            row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
            if ri==0:row._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
            for ci,c in enumerate(row.cells):
                c.width=Inches(widths[ci]);shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'17365D' if ri==0 else ('F4F7FA' if ri%2 else 'FFFFFF'));c._tc.get_or_add_tcPr().append(shade)
                for p in c.paragraphs:
                    p.paragraph_format.space_after=Pt(4)
                    if ri==0:p.paragraph_format.keep_with_next=True
                    for run in p.runs:
                        run.font.name='Microsoft JhengHei';run.font.size=Pt(9);run.bold=ri==0
                        if ri==0:run.font.color.rgb=RGBColor(255,255,255)
        before._p.addprevious(t._tbl);para('',before=before);return t
    p=para('實測重點與閱讀指引','Heading 1');p.paragraph_format.page_break_before=True
    para('本研究的主要主張是：在固定信用分析挑戰集、相同基礎模型／工具／預算下，CreditGuard提高必要證據與政策的分析完整性，並非每一項指標都較優。主要證據只來自2026/12/15–16完成的原75案版本。[15]')
    table(['主要指標／成本','ReAct任務移植','CreditGuard原75案'],[
        ['完整分析成功','54/75（72.0%）','73/75（97.3%）'],
        ['轉介正確率','97.3%','97.3%（相同）'],
        ['平均回傳token／案','14,584','16,510（+13.2%）'],
        ['平均工具／案','5.04','5.29'],
        ['配對主要檢定','差+25.33個百分點','exact p=0.00002098']], [2.25,2.0,2.1])
    para('ReAct來源：Yao等（ICLR 2023）的公開方法與作者ysymyth/ReAct固定commit 6bdb3a1，移植其Thought→Action→Observation工具迴圈到信用分析；不是與原論文不同任務的分數直接比較。ReAct也可使用verify工具，CreditGuard額外採領域規劃與強制結案驗證；因此評估的是整體流程設計，非純提示或純LLM的單一因素效果。[6,14]')
    para('閱讀主線：第1–5章說明動機、相關技術與系統；第6–12章保留原型、規劃及實作界線；第13章為正式75案結果、成本與敏感性分析；第14–16章為不同版本的補充與失敗紀錄；第17章只依原75案主張主要優勢。後續測試不與75案合併。')
    para('版本界線：v3.1另6人中，CG42/42題、ReAct28/42題，兩組無漏答，但配對p=0.0625；ReAct套用相同編譯層的離線控制亦42/42。這支持編譯模組的交付價值，未證明新版自主規劃較強。v4僅一名客戶兩組完成、皆超預算，已因時間與額度限制停止，不作優勢或顯著性結論。[16]')
    # Clarify stopped extension before conclusion; never replace old run records.
    conclusion=next(p for p in doc.paragraphs if p.text==changes['17. 結論'] and p.style.name.startswith('Heading'))
    conclusion.paragraph_format.page_break_before=True
    para('16.6 v4依賴規劃與快取延伸的停止範圍','Heading 2',before=conclusion)
    para('曾完成依賴規劃、多輪欄位指紋快取與9項本機測試，並依15個百分點的假設差異規劃96對、約82%檢定力。然而正式啟動後，僅同一名客戶兩組完成：ReAct13請求／44015token，CG15請求／42246token，均不符合40000token主指標。另發現模型行動編號與自動步驟不一致時，嚴格解析會浪費預算。這些紀錄原樣保留，不能據此宣稱新版較準、較省或較快。',before=conclusion)
    para('使用者因時間與每日額度限制停止96人方案。未完成樣本不作統計檢定，亦不把本機重放當成獨立LLM實測。本次報告整理不新增API呼叫、不重啟分日排程；後續若修正解析器或批次協定，須另立版本與公平基準。來源：outputs/dependency_v4_20261217/status.json及runs/、DEPENDENCY_V4_SCOPE_REVISION.md。[16]',before=conclusion)
    # Main conclusion emphasizes a defensible original-version claim.
    ps=doc.paragraphs;ci=next(i for i,p in enumerate(ps) if p._p is conclusion._p)
    conclusion_texts=[
      '本研究由期中單次違約預測延伸至自主選工具、證據驗證與人工轉介。主要成果為原75案固定版本：在相同Gemini、信用工具與預算條件下，CreditGuard完整分析73/75（97.3%），公開ReAct方法的信用任務移植基準54/75（72.0%）；差25.33個百分點，雙尾exact McNemar p=0.00002098，95%分層配對區間為17.33至33.33個百分點。這是固定挑戰情境下分析完整性的優勢，包含程式驗證的作用，非違約分類Accuracy提升。[15]',
      '模型分歧與臨界分層分別觀察到CG10/10對ReAct1/10、CG10/10對4/10；這些僅作描述性拆解，不能另稱情境顯著。工具軌跡、21次缺證據結案拒絕及8個報告欄位修正提供可追溯機制證據，但未隔離各元件的獨立因果效果。[15]',
      '成本與平手結果同樣保留：CG平均token約16510、ReAct14584，增加13.2%；轉介正確率兩組同為97.3%。單次API耗時受服務與重試影響，不主張穩定速度優勢；固定規則僅有原15案先導結果，未在75案重跑。系統的主要價值是以額外成本提升受控任務的完整交付。[15]',
      '新版不是主結果的延伸證明：v2嚴格品質未改善；初版v3存在token超額；v3.1六人p=0.0625，且相同編譯層ReAct控制可追平；v4大規模方案已停止。不同版本、客戶與指標不合併。本研究不宣稱所有客戶永不漏答、全面優於公開Agent、純LLM規劃較強、全面防注入或已證實真實授信效益。[16]']
    for p,text in zip(ps[ci+1:ci+5],conclusion_texts):replace_text(p,text)
    # Reproducible public-code and local-study records added to existing references.
    appendix=next(p for p in doc.paragraphs if p.text.startswith('附錄 A'))
    for text in [
      '[14] ysymyth. ReAct [Source code, MIT]. Fixed commit 6bdb3a1fd38b8188fc7ba4102969fe483df8fdc9, hotpotqa.ipynb. https://github.com/ysymyth/ReAct/blob/6bdb3a1fd38b8188fc7ba4102969fe483df8fdc9/hotpotqa.ipynb . 本專案保留逐步工具迴圈，改用Gemini及信用工具，非原任務原分數重現。',
      '[15] 陳浚豪（2026）。CreditGuard與ReAct原75案配對實測。2026/12/15–16，FINAL_PROJECT/outputs/react_expanded_20261215/：preregistration.json、frozen_manifest.json、summary.csv、paired_statistics.json、scenario_breakdown.csv、verification_events.csv、sensitivity_summary.json、audit.json及150份runs。',
      '[16] 陳浚豪（2026）。不同版本補充測試與範圍紀錄。2026/12/17，FINAL_PROJECT/outputs/robustness_20261217/、budget_v2_20261217/、answer_v3_20261217/、answer_v3_compact_20261217/、dependency_v4_20261217/。各資料夾獨立方案、評分與原始紀錄，不併入75案主檢定。']:
        para(text,before=appendix)
    doc.core_properties.title='CreditGuard期末報告：原75案分析完整性與成本取捨'
    doc.core_properties.subject='Main75 paired evidence; version-specific supplementary limitations; offline editorial update'
    report=OUT/'CreditGuard_期末報告_75案主結果_20261217_REVIEW.docx';doc.save(report)
    # Update the existing editable13-slide source while preserving its design.
    old=WS/'work/final-deck-answer-v3-20261217';content=read(old/'content.json')
    titles={0:'CreditGuard-Agent',2:'領域規劃與證據驗證提高分析完整性',3:'原75案採相同模型、工具與預算配對比較',
      6:'原75案：完整分析成功率提升25.3個百分點',7:'原75案：差距集中在模型分歧與臨界情境',
      8:'完整性提升的代價：平均token增加13.2%',9:'新版測試分開呈現，不能延用舊版優勢',11:'主要貢獻：以額外成本提高完整交付'}
    scripts=[
      '老師好，我的專題是CreditGuard信用風險自主分析。今天以已完成的七十五案配對實測，說明分析完整性的改善、成本，以及新版測試的限制。',
      '期中完成違約預測，但有機率還不夠。我希望確認資料是否可信、模型是否分歧、哪些輸入敏感。SHAP、LIME與反事實能提供解釋；本研究進一步處理何時選工具、補證據及停止。預測器與Agent流程分開評估。',
      'ReAct是公開的Agent方法，不是另一個信用預測模型。我依Yao等人的論文及作者固定版本，移植逐步思考、行動、觀察迴圈。兩組使用相同Gemini和工具；CreditGuard加入領域規劃與強制結案驗證。缺證據時退回模型補測，驗證器只讀已取得的工具結果，不讀評分答案。',
      '主實驗先固定七十五名不同客戶，兩組共一百五十次分析，各組提示也事先凍結。共同限制是九次行動、九次生成請求，以及四萬token停止門檻。完整分析必須同時答對決策、問題代碼、機率，並具備必要證據。服務失敗也計入，沒有看到顯著就提早停止。',
      '這三例取自真實工具軌跡。資料異常時停止預測並轉介；模型分歧的案例，缺敏感性證據而被退回，模型補測後發現分類翻轉；特徵相關時，模型補做帳單群組測試。自主任務選擇與程式結案控制共同構成系統。',
      '敏感性測試實際涵蓋四十三名客戶，對十三個金額欄位做正負百分之五擾動，其中八案翻轉分類。每案最大局部反應最常出現在額度，其次是當期帳單。案例X零四三的額度減少百分之五，預測機率由二十七點六二升至三十七點七一。這是模型局部反應，不是違約因果效果。',
      '主結果是CreditGuard成功七十三案，ReAct五十四案，完整分析成功率從百分之七十二提升到九十七點三，差二十五點三三個百分點。配對檢定p約二點一乘以十的負五次方，區間約十七點三到三十三點三個百分點。兩組轉介正確率相同，所以主要優勢是分析完整性，不是所有決策都更準。',
      '分情境看，模型分歧十案中，ReAct完整成功一案、CreditGuard十案；臨界十案則是四案對十案。資料異常和注入兩組相同。這些拆解只作描述，不另外宣稱情境顯著，也不把挑戰集比例當成真實客群比例。',
      '完整性有成本。平均token約從一萬四千五百八十四增加到一萬六千五百一十，多百分之十三點二；工具次數也略增。我主張以額外成本換取更完整分析，不主張全面較快。耗時受API服務波動影響，未證明穩定速度優勢。',
      '新版結果保留為補充。v2沒有改善嚴格品質；初版v3有token超額。v3.1另六名客戶雖通過四十二題，但配對p為零點零六二五，尚未顯著。ReAct套用相同編譯層的離線控制也全對，顯示編譯模組的作用，未證明新版規劃較強。v4大規模方案已停止，各版本不合併。',
      '人工轉介依資料異常、疑似注入、模型分歧、臨界與敏感性條件觸發。三個注入模板各測五名客戶，兩組觀察到的攻擊成功率都為零。因沒有無防禦對照和真實外洩工具，不宣稱全面資安優勢，人工實際覆核也尚未驗證。',
      '我的主要貢獻，是在相同基礎模型、工具與預算下，讓原七十五案版本的必要證據與政策交付更完整，代價是較多token。每次缺證據結案、補測與報告修正都可追溯。這支持特定信用分析任務的工程優勢，不代表純LLM推理或所有公開Agent的普遍優劣。',
      '最後一頁列出公開論文、作者程式與本研究原始紀錄，所有主要數字都可追溯。謝謝老師。']
    seconds=[10,25,35,30,25,30,40,20,25,35,20,30,5]
    assert sum(seconds)==330
    newsource='[15] 已停止延伸：FINAL_PROJECT/outputs/dependency_v4_20261217/status.json與runs/。僅同一客戶兩組完成且均超40000token，未作推論；本次整理不增加API。'
    for i,row in enumerate(content['slides']):
        row['title']=titles.get(i,row['title']);row['script']=scripts[i];row['seconds']=seconds[i]
        if i in [9,11,12]:row['sources'].append(newsource)
    # Correct original notes numbering: exact sources remain visible and in notes.
    content['slides'][8]['sources']=['[10] 原75案：FINAL_PROJECT/outputs/react_expanded_20261215/summary.csv，avg_tokens14583.64／16509.733333，avg_tools5.04／5.293333。時間不含跨日等待，不能據此宣稱穩定速度優勢。']
    content['slides'][3]['sources']=['[10] 原75案：preregistration.json、frozen_manifest.json、schedule.json、audit.json及150份runs；每組各2次429，均保留計失敗。']
    dump(BUILD/'content.json',content)
    b=(old/'build.mjs').read_text(encoding='utf-8').replace('work/final-deck-answer-v3-20261217','work/final-deck-75-main-20261217').replace('outputs/final_presentation_answer_v3_20261217','outputs/final_presentation_75_main_20261217')
    b=b.replace('CreditGuard_期末實測成果_20261217_answer_v3_REVIEW2.pptx','CreditGuard_期末簡報_75案主結果_20261217_REVIEW.pptx').replace('validation_v3_answer2.json','validation_75_main.json')
    b=b.replace('ReAct配對實測與多問題追問補測','原75案配對實測，分析完整性與成本取捨')
    start=b.index('// 3. Mechanism');end=b.index('// 4. Controlled',start)
    b=b[:start]+'''// 3. Mechanism and provenance, original75 version.
{
 const s=slide(2,'公開ReAct方法移植，兩組同模型與工具，差異是領域規劃與強制驗證','來源：[2–3] Yao等ICLR2023，ysymyth/ReAct固定commit 6bdb3a1；[10] 本研究原75案');
 const xs=[62,299,536,773,1010];const labels=['資料與安全\\n檢查','LLM自主\\n選工具','真實工具\\n結果回填','證據與數值\\n驗證','報告或\\n人工轉介'];
 xs.forEach((x,i)=>{rect(s,x,190,208,110,i===3?C.pale:C.light,C.line,1);txt(s,labels[i],x+10,208,188,74,19,C.navy,true,'center');if(i<4)arrow(s,x+211,236,23);});
 rect(s,876,300,2,30,C.teal);rect(s,402,300,2,30,C.teal);
 s.shapes.add({name:'Evidence feedback arrow',geometry:'leftArrow',position:{left:402,top:322,width:476,height:17},fill:C.teal,line:noLine});
 txt(s,'缺證據時退回LLM，由LLM決定補測工具',303,350,700,30,17,C.teal,true,'center');
 table(s,['共同與差異','ReAct任務移植','CreditGuard原75案'],[['共同能力','Gemini、信用工具、可選verify','相同模型、工具及預算'],['額外設計','一般ReAct逐步工具迴圈','領域規劃＋強制結案驗證']],62,398,[250,453,453],182,17);
 txt(s,'驗證器只讀已取得工具證據，系統改善包含程式協助',64,604,1150,34,16,C.muted);
}
''' + b[end:]
    b=b.replace('原75案確認性比較，另以12名新客戶作四類問題覆蓋補測','75名新客戶，150次分析；樣本、提示與主要檢定在API前凍結')
    b=b.replace("['每案預算上限','9行動、9生成請求、40,000 token']","['每案共同限制','9行動、9生成請求、40,000 token停止門檻']")
    b=b.replace('提示不同，預算上限相同。排除先前30名客戶，保留4次配額失敗','各組提示預先固定。排除先前30名客戶，4次配額失敗計入主分析')
    start=b.index('// Actual v3 paired results');end=b.index('// 10. Human boundaries',start)
    b=b[:start]+'''// 9. Original75 cost tradeoff.
{
 const s=slide(8,'原75案：品質與成本同時報告，不能以單次API耗時主張穩定加速','來源：[10] summary.csv及原始usage；成本包含失敗案例，時間不含整批跨日等待');
 heading(s,'每案平均回傳token',62,184,550);
 singleCompare(s,[+r.avg_tokens,+c.avg_tokens],{left:72,top:250,width:540,height:310},'#,##0',25000);
 table(s,['每案平均成本','ReAct','CreditGuard'],[['工具次數','5.04','5.29'],['LLM請求','5.04','5.29'],['模型評估次數','13.68','17.84'],['非節流秒數','16.06','14.76']],660,216,[252,153,153],306,16.5);
 txt(s,'完整分析成功率差＋25.33個百分點',64,568,1148,32,19,C.navy,true);
 txt(s,'平均token增加13.2%，轉介正確率兩組相同',64,609,1148,32,18,C.teal,true);
}
// 10. Later-version limitations, never pooled with75.
{
 const s=slide(9,'以下是不同新客戶、不同版本的補充，不能套用原75案的顯著性','來源：[12–15] v2、v3、v3.1各自方案與原始紀錄，v4延伸已停止');
 table(s,['版本／新客戶','嚴格通過題數\\nReAct／CreditGuard','觀察到的限制'],[
 ['v2／6人','23/36／14/36','均無漏答，CG嚴格品質較低'],
 ['v3／12人','51/84／84/84','CG有7/12段token超額'],
 ['v3.1／另6人','28/42／42/42','配對p=0.0625，尚未顯著'],
 ['v4／僅1人兩組','未完成大規模方案','兩組均超額，已停止，未推論']
 ],62,185,[230,340,586],350,15.5);
 txt(s,'v3.1同編譯層ReAct離線控制也達42/42',64,560,1150,34,18,C.navy,true);
 txt(s,'支持編譯模組的交付價值，自主規劃額外優勢仍待驗證',64,606,1150,34,17,C.teal,true);
}
''' + b[end:]
    start=b.index('// 11. Defensible');end=b.index('// 12. References',start)
    b=b[:start]+'''// 12. Defensible main-version contribution.
{
 const s=slide(11,'主張限定原75案固定版本與此信用挑戰集，不要求所有指標獲勝','來源：[10] 主結果與驗證稽核；[12–15] 不同版本補充與停止紀錄');
 table(s,['主要貢獻','實際證據','解讀界線'],[
 ['完整分析較可靠','97.3%對72.0%\\n配對p=0.00002098','含證據驗證的整體流程效果'],
 ['缺證據結案可追溯',`${audit.verification_rejections}次拒絕結案\\n${audit.verified_corrected_fields}個欄位依觀察修正`,'未隔離各元件獨立因果效果'],
 ['品質與成本明確','完整率差＋25.33個百分點\\n平均token多13.2%','不主張全面較準、較快或較省']
 ],62,187,[299,430,427],318,18);
 txt(s,'固定規則僅原15案先導；人工覆核、族群公平與商業效益仍待驗證',64,545,1148,39,16,C.muted);
 txt(s,'原75案是主要證據，新版限制完整保留，各輪樣本不合併',64,603,1148,36,18,C.teal,true);
}
''' + b[end:]
    b=b.replace('[11–14] 四類補測、多輪預算修正與逐題證據編譯，分開保留原始紀錄','[11–15] 多問題與新版測試分開保留；v4已停止，不新增API實驗')
    b=b.replace('/\\[(11|12|13|14)\\]/','/\\[(11|12|13|14|15)\\]/')
    b=b.replace('目標時間約5分25秒，保留約35秒緩衝。','目標時間約5分30秒，保留約30秒緩衝。')
    b=b.replace('第8頁只說「原優勢集中在模型分歧與臨界案例」；第11頁只說「兩組原安全結果相同」。原主要結果、第9頁新補測及成本頁保留。','第5頁只講一個工具軌跡，第8頁只講分歧與臨界的描述性結果；保留第7頁主結果、第9頁成本及第10頁新版限制。')
    note='本研究原75案，outputs/react_expanded_20261215/summary.csv；ReAct平均14583.64token、CreditGuard16509.733333333334token，增13.2%，包含服務失敗案例。'
    b=re.sub(r" 'ppt/charts/chart4.xml':[^\n]+"," 'ppt/charts/chart4.xml':"+json.dumps(note,ensure_ascii=False),b)
    b=b.replace('requiredNativeChartOwnerSlides:[6,7,8,10]','requiredNativeChartOwnerSlides:[6,7,8,9]')
    (BUILD/'build.mjs').write_text(b,encoding='utf-8')
    shutil.copyfile(old/'chart_sources.py',BUILD/'chart_sources.py')
    render=(old/'render_powerpoint.ps1').read_text(encoding='utf-8-sig').lstrip('\ufeff')
    render=render.replace('work\\final-deck-answer-v3-20261217','work\\final-deck-75-main-20261217').replace('outputs\\final_presentation_answer_v3_20261217','outputs\\final_presentation_75_main_20261217')
    render=render.replace('CreditGuard_期末實測成果_20261217_answer_v3_REVIEW2','CreditGuard_期末簡報_75案主結果_20261217_REVIEW')
    render=render.replace('$test.Slides.Item(9)','$test.Slides.Item(10)')
    (BUILD/'render_powerpoint.ps1').write_text(render,encoding='utf-8-sig')
    print(json.dumps({'report':str(report),'slides':13,'planned_seconds':330,'api_calls':0},ensure_ascii=True))

if __name__=='__main__':main()
