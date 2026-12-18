"""Finalize visually reviewed originals and prepare the oral manuscript."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import zipfile
import xml.etree.ElementTree as E
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parent;WS=ROOT.parent
OUT=ROOT/'outputs/final_75_main_20261217';BUILD=WS/'work/final-deck-75-main-20261217'
PUB=WS/'outputs/final_presentation_75_main_20261217'

def main():
    p=argparse.ArgumentParser();p.add_argument('--reviewed-report-pages',type=int,required=True);p.add_argument('--reviewed-slides',type=int,required=True);a=p.parse_args()
    assert a.reviewed_report_pages==33 and a.reviewed_slides==13
    assert len(list((OUT/'report_render').glob('page-*.png')))==33
    content=json.loads((BUILD/'content.json').read_text(encoding='utf-8'));assert sum(v['seconds'] for v in content['slides'])==330
    native=json.loads((BUILD/'powerpoint_receipt.json').read_text(encoding='utf-8-sig'));assert native['representative_table_edits_reopened'] and native['native_charts']==4
    source=PUB/'CreditGuard_期末簡報_75案主結果_20261217_REVIEW.pptx'
    with zipfile.ZipFile(source) as z:
        texts=[' '.join(E.fromstring(z.read(n)).itertext()) for n in z.namelist() if n.startswith('ppt/notesSlides/notesSlide') and n.endswith('.xml')]
        assert len(texts)==13 and all('Sources' in t for t in texts)
        assert any('同編譯層' in t or '相同編譯層' in t for t in texts)
        assert any('6bdb3a1' in t for t in texts)
        assert all(any(v['script'] in t for t in texts) for v in content['slides'])
    files=[]
    for folder,stem,exts in [(OUT,'CreditGuard_期末報告_75案主結果_20261217',['.docx','.pdf']),
                              (PUB,'CreditGuard_期末簡報_75案主結果_20261217',['.pptx','.pdf'])]:
        for ext in exts:
            src=folder/(stem+'_REVIEW'+ext);target=folder/(stem+ext);shutil.copyfile(src,target)
            assert src.read_bytes()==target.read_bytes();files.append(target)
    # Revised source index, matching CURRENT slide positions and numbering.
    refs=(WS/'work/final-deck-20261217/full_sources.md').read_text(encoding='utf-8').split('## 實測來源對照')[0]
    refs+='''## [11] 多問題補測

FINAL_PROJECT/outputs/robustness_20261217/，12名新客戶、36次執行；每組120題。不同問法重複不算獨立客戶，與75案分開。

## [12] v2多輪預算修正

FINAL_PROJECT/outputs/budget_v2_20261217/，3名回歸、6名新客戶，分開呈現。新客戶嚴格通過ReAct23/36、CG14/36，不能宣稱新版品質較好。

## [13] v3逐題證據編譯

FINAL_PROJECT/outputs/answer_v3_20261217/，12名新客戶、24次API分析，各84題；CG84/84，但7/12段token超額。同層控制為離線重播，非新增獨立Agent實驗。

## [14] v3.1精簡提示

FINAL_PROJECT/outputs/answer_v3_compact_20261217/，另6名新客戶、12次分析，各42題。ReAct28/42、CG42/42，兩組無漏答；客戶等權exact sign-flip p=0.0625，未達0.05；不能把42題當成42名獨立客戶。同編譯層ReAct離線控制42/42，不證明CG規劃較強。

## [15] v4延伸停止紀錄

FINAL_PROJECT/outputs/dependency_v4_20261217/status.json與runs/，96人方案已停止，僅一名客戶兩組完成。ReAct44015token、CG42246token均超40000，未作統計推論。本機9項測試是功能驗證，不能替代Agent實測。

## 簡報頁次與實測來源

|頁次|用途|證據|
|---|---|---|
|2|動機及預測器區別|UCI資料、SHAP/LIME/反事實文獻、outputs/real_data/model_comparison.csv|
|3|ReAct來源與工程差異|作者固定commit、REACT_REPRODUCTION.md、react_credit.py|
|4|75案公平設定|react_expanded_20261215/preregistration.json、frozen_manifest.json、schedule.json|
|5|自主工具軌跡|原75案runs/creditguard_X046.json、creditguard_X024.json、creditguard_X036.json|
|6|敏感性|原75案sensitivity_summary.json、sensitivity_evidence.csv、X043工具回傳|
|7|主要結果與配對檢定|原75案summary.csv、paired_statistics.json；原75案版本，非最新版本|
|8|六情境描述性拆解|原75案scenario_breakdown.csv、case_scores.csv；不另作多重顯著性宣稱|
|9|原75案成本|summary.csv與provider usage；非節流耗時不含整批跨日停等|
|10|新版限制|[12–15]各自獨立方案、逐題分數、usage、停止狀態|
|11|人工與安全範圍|原75案human_review_queue.csv、三模板15名注入客戶；無真實人工覆核及無防禦對照|
|12|貢獻與界線|原75案audit.json、verification_events.csv及新版補充|
|13|參考資料|公開來源[1–9]、原75案[10]及補充[11–15]|

## 主張範圍

原75案固定挑戰集、同Gemini／信用工具／預算下，完整分析成功54/75對73/75，差25.33個百分點，exact McNemar p=0.00002098；95%分層配對bootstrap區間17.33至33.33個百分點。CG平均token多13.2%，轉介正確率相同。指標包括程式驗證的作用，與違約預測Accuracy、純LLM推理及普遍Agent優劣分開。

本表編號對應簡報；Word報告保留原參考文獻編號，其[14]為作者程式、[15]為原75案、[16]為新版補充。

本次更新只重整保存的實測紀錄，沒有新增API請求、修改既有有效結果或重新啟動大規模實驗。
'''
    (PUB/'CreditGuard_參考資料與數據對照_75案主結果_20261217.md').write_text(refs,encoding='utf-8')
    manuscript=PUB/'CreditGuard_6分鐘中文口述稿_20261217.md'
    shutil.copyfile(manuscript,PUB/'CreditGuard_6分鐘中文口述稿_75案主結果_20261217.md')
    # Word oral script uses the supplied report's styles, page setup and fonts.
    oral=Document(OUT/'CreditGuard_期末報告_75案主結果_20261217.docx')
    for child in list(oral._element.body):
        if child.tag!=qn('w:sectPr'):oral._element.body.remove(child)
    normal=oral.styles['Normal'];normal.font.name='Microsoft JhengHei';normal.font.size=Pt(11)
    normal.paragraph_format.line_spacing=1.15;normal.paragraph_format.space_after=Pt(6)
    oral.add_heading('CreditGuard中文口述稿',0)
    oral.add_paragraph('原75案主結果版，13頁簡報。建議5分30秒，預留30秒緩衝。全文約1351字元；英文、數字與換頁會影響實際時間，請依自己的語速計時排練。')
    t=oral.add_table(rows=1,cols=3);t.autofit=False
    for column,w in zip(t.columns,[.5,4.7,1.0]):column.width=Inches(w)
    for c,text,w in zip(t.rows[0].cells,['頁次','內容','建議時間'],[.5,4.7,1.0]):c.text=text;c.width=Inches(w)
    total=0
    for i,row in enumerate(content['slides'],1):
        total+=row['seconds']
        for c,text in zip(t.add_row().cells,[str(i),row['title'],f'{row["seconds"]}秒']):c.text=text
    for ri,row in enumerate(t.rows):
        row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
        if ri==0:row._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
        for ci,c in enumerate(row.cells):
            c.width=Inches([.5,4.7,1.0][ci])
            shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'17365D' if ri==0 else ('F4F7FA' if ri%2 else 'FFFFFF'));c._tc.get_or_add_tcPr().append(shade)
            for p in c.paragraphs:
                p.paragraph_format.space_after=Pt(2)
                for r in p.runs:r.font.size=Pt(9);r.bold=ri==0;r.font.color.rgb=RGBColor(255,255,255) if ri==0 else RGBColor(0,0,0)
    oral.add_paragraph('')
    for i,row in enumerate(content['slides'],1):
        h=oral.add_heading(f'第{i}頁　{row["title"]}（{row["seconds"]}秒）',2)
        h.paragraph_format.keep_with_next=True
        oral.add_paragraph(row['script'])
    oral.add_heading('排練與答辯提醒',2)
    oral.add_paragraph('超時時，第5頁只講一個軌跡，第8頁只講模型分歧與臨界。保留第7頁主結果、第9頁成本、第10頁新版限制。25.33是百分點，不是相對增加25.33%；97.3%是完整分析成功率，不是違約預測Accuracy。資料來源見簡報備忘稿與參考資料對照檔。')
    oral.core_properties.title='CreditGuard中文口述稿：原75案主結果'
    oralpath=PUB/'CreditGuard_6分鐘中文口述稿_75案主結果_20261217.docx';oral.save(oralpath)
    review={'report_pages':33,'presentation_slides':13,'all_report_pages_visually_reviewed':True,'all_presentation_slides_visually_reviewed':True,
      'renderers':['Microsoft Word PDF export plus Poppler','Microsoft PowerPoint native PNG/PDF export'],
      'report_revision_check':'After all33 pages inspected, moved conclusion to new page. Rerendered all33; only29,30 changed and both were inspected again.',
      'planned_oral_seconds':330,'script_characters':sum(len(v['script']) for v in content['slides']),
      'native_chart_count':4,'native_table_count':12,'all13_notes_have_sources':True,'api_requests':0,
      'scope':'Original75 main result; version controls/cost/failures disclosed; v4 remains paused.',
      'files':{str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    (OUT/'final_review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'final_files':len(files),'oral_docx':str(oralpath),'seconds':total,'reviewed_report_pages':33},ensure_ascii=True))

if __name__=='__main__':main()
