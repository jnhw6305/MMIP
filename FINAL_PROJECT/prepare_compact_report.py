"""Build a concise, vector PDF report and a timed Chinese oral script; no API."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor, white
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from docx import Document
from docx.shared import Pt, Inches
from docx.oxml.ns import qn
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs/final_compact_20261219'
DATA=ROOT/'outputs/react_expanded_20261215'
W,H=960,540
INK='#15384D';TEAL='#087E83';MUTED='#596D79';PALE='#EDF5F5';LINE='#D6E2E6';ORANGE='#B36A25'

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

SCRIPTS=[
('CreditGuard：信用風險分析與證據驗證',15,'老師好，我的專題從信用卡違約預測，延伸到分析流程與證據驗證。今天會分開說明原本使用Gemini的比較實驗，以及現在已上線、不使用語言模型API的網頁成品。'),
('研究動機：從預測，延伸到完整分析',25,'期中完成的是違約機率預測，但實際分析還要回答：資料有沒有異常、兩個模型是否分歧，以及哪些輸入特別敏感。SHAP、LIME與反事實解釋提供不同角度的說明；本研究補上工具選擇、證據檢查與轉介流程，並不是取代這些解釋方法。'),
('兩種版本：研究實驗與目前成品',35,'上方是原實驗版本：Gemini根據工具觀察選擇下一步，CreditGuard再檢查證據是否齊全。下方是目前公開成品：改由明確的條件規則規劃工具，使用多樣化模板回答。兩版共用保存的預測模型與分析工具，但規劃方式不同，不能把舊版正確率直接套用到新版，也沒有自行訓練語言模型。'),
('三種情境：觀察結果決定下一步',30,'第一種情境是資料異常，例如年齡超出範圍，系統停止數值分析並轉介。第二種是模型差距超過二十個百分點，需要保留分歧證據，完整審核再補做敏感性測試。第三種是額度利用率和帳單相關性都高，系統增加群組測試。現行網頁的這些分支由規則決定。'),
('Sensitivity Test：找出敏感輸入',35,'敏感性測試讓十三個金額欄位分別增加與減少百分之五，再比較機率與分類。原實驗中，實際執行測試的四十三位客戶有八位出現分類翻轉。例子X043的額度降低百分之五，機率從二十七點六二升到三十七點七一。這是局部模型反應，不能解讀為因果關係或全體客戶的重要性排序。'),
('75案配對實測：完整正確率提升',40,'主要實驗使用七十五名新客戶，兩組共一百五十次分析，並共用Gemini、信用模型、工具與預算。ReAct來自Yao等人的公開方法與作者程式，本研究將它移植到信用任務。CreditGuard完整正確七十三案，ReAct五十四案，差二十五點三三個百分點，配對檢定達顯著。評分依研究政策與工具證據，不是獨立專家或真實授信效益驗證。'),
('成本取捨：完整性增加，決策率相同',25,'這個改善有成本。CreditGuard平均token增加約百分之十三點二，模型評估次數也增加；兩組的轉介判斷正確率同為百分之九十七點三。因此我主張的是原版本分析完整性的改善，並不主張所有指標都更好。現在無API版的零token，則是另一種架構，不能當作相同條件下擊敗ReAct的證據。'),
('Human-in-the-loop與三類注入情境',35,'人工轉介條件包含資料異常、疑似注入、模型分歧、接近門檻與擾動翻轉。注入情境分別放在客戶備註、外部文件與工具附加文字，防線是資料不作指令、工具白名單與證據檢查。原實驗十五個攻擊案例兩組都沒有成功攻擊；它們只有三種基礎模板，也沒有真實外洩工具，不能宣稱全面防禦，更尚未量出防禦本身的增量成本。'),
('五個評估面向：已量測與待驗證',30,'預測效果以六千筆測試資料的AUC與F1衡量；分析品質則看證據完整、數值引用與敏感性結果。隱私方面，現行版不把輸入送給外部語言模型，但資料仍會傳到Render後端。公平性需要再做族群錯誤率與樣本量檢查，目前不能宣稱已改善。成本也要區分token、工具次數與主機運算。'),
('無API網頁：可操作、可追問、可查核',30,'目前公開網頁可以手動輸入二十三欄、上傳JSON或產生隨機範例。支援的信用問題可一次多題，也能追問百分比；資料改變後舊證據會失效。已通過十五項既有測試、八項新增真實模型測試，以及公開瀏覽器八輪互動。回答句型會輪替，但數值不變；這些是功能驗證，不是新版正確率估計。'),
('遞進嘗試：進步與失敗都保留',40,'遞進過程不是每次都更好。十五案先導測試中，固定規則與CreditGuard同為全對，所以不能主張贏過固定規則。v2解決漏答後，六名新客戶的嚴格正確題數反而低於ReAct。v3.1加入答案編譯後改善，但同編譯層ReAct也能全對，且六人配對檢定未顯著。v4僅跑完一組配對且超預算，方案因時間與額度停止；目前無API版則以可用性與成本獨立驗證。'),
('貢獻與主張邊界',25,'我的貢獻是信用模型整合、證據約束、資料變動後的快取管理，以及可重現的比較與部署。可以主張原七十五案中分析完整性提升，也能展示現在真正可操作的無API成品；不能說自行訓練了語言模型，或目前網頁已達同樣正確率。後續應用新案例驗收現行版本，再比較條件規劃與固定流程。'),
('參考資料與重現入口',5,'參考資料與原始紀錄列在這頁，程式和成品都可從GitHub開啟。謝謝老師。'),
]

REFERENCES=[
('[1] 資料集','Yeh & Lien；UCI Default of Credit Card Clients，30,000筆、23欄。','https://archive.ics.uci.edu/dataset/350/defaultofcreditcardclients'),
('[2] ReAct','Yao et al. (ICLR 2023), ReAct: Synergizing Reasoning and Acting in Language Models.','https://arxiv.org/abs/2210.03629'),
('[3] 作者程式','ysymyth/ReAct，hotpotqa.ipynb；固定commit 6bdb3a1fd38b8188fc7ba4102969fe483df8fdc9。','https://github.com/ysymyth/ReAct/blob/6bdb3a1fd38b8188fc7ba4102969fe483df8fdc9/hotpotqa.ipynb'),
('[4] SHAP','Lundberg & Lee (2017), A Unified Approach to Interpreting Model Predictions.','https://arxiv.org/abs/1705.07874'),
('[5] LIME','Ribeiro, Singh & Guestrin (2016), Why Should I Trust You?','https://arxiv.org/abs/1602.04938'),
('[6] 反事實解釋','Wachter, Mittelstadt & Russell (2018), Counterfactual Explanations without Opening the Black Box.','https://arxiv.org/abs/1711.00399'),
('[7] 原始實測','本研究：原75案、150份run、凍結方案、配對統計與敏感性摘要。','https://github.com/jnhw6305/MMIP/tree/main/FINAL_PROJECT/outputs/react_expanded_20261215'),
('[8] 版本與成品','本研究：各版失敗紀錄、模型權重、local_rule_agent.py與部署JSON驗證。','https://github.com/jnhw6305/MMIP/tree/main/FINAL_PROJECT'),
('[9] 公開部署','Render官方：Deploys／Free；免費主機休眠與部署行為。','https://render.com/docs/free'),
]

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--font',default='C:/Windows/Fonts/msjh.ttc');a=parser.parse_args()
    OUT.mkdir(exist_ok=True)
    pdfmetrics.registerFont(TTFont('JH',a.font,subfontIndex=0))
    bold=Path(a.font).with_name('msjhbd.ttc')
    pdfmetrics.registerFont(TTFont('JHB',str(bold if bold.exists() else a.font),subfontIndex=0))
    summary={r['mode']:r for r in rows(DATA/'summary.csv')};stats=read(DATA/'paired_statistics.json');sens=read(DATA/'sensitivity_summary.json')
    model={r['model']:r for r in rows(ROOT/'outputs/real_data/model_comparison.csv') if r['policy']=='f1'}
    pilot={r['mode']:r for r in rows(ROOT/'outputs/react_port/summary.csv')}
    public=read(ROOT/'outputs/local_rules_20261218/public/ui_receipt.json')
    assert stats['n']==75 and int(summary['creditguard']['successes'])==73 and int(summary['react']['successes'])==54
    assert public['status']['mode']=='local_rules' and public['gemini_requests']==0 and public['questions_tested']==8
    total_seconds=sum(s[1] for s in SCRIPTS);assert total_seconds<=400
    script_chars=sum(len(s[2]) for s in SCRIPTS)
    assert script_chars<2000,(script_chars,'Shorten script for 7-minute limit')
    report=OUT/'CreditGuard_期末報告_圖表精簡版_20261219.pdf'
    c=canvas.Canvas(str(report),pagesize=(W,H),pageCompression=1);c.setTitle('CreditGuard：信用風險分析與證據驗證');c.setAuthor('陳浚豪')
    checks=[]
    def box(x,y,w,h,fill=PALE,stroke=LINE):
        c.setFillColor(HexColor(fill));c.setStrokeColor(HexColor(stroke));c.setLineWidth(.7);c.rect(x,H-y-h,w,h,fill=1,stroke=1)
    def text(t,x,y,w,h=32,size=15,color=INK,bold=False,align=0):
        style=ParagraphStyle('t',fontName='JHB' if bold else 'JH',fontSize=size,leading=size*1.4,textColor=HexColor(color),alignment=align,wordWrap='CJK',spaceAfter=0)
        p=Paragraph(escape(str(t)).replace('\n','<br/>'),style);pw,ph=p.wrap(w,h)
        assert ph<=h+.5,(page,t,ph,h)
        assert 0<=x and x+w<=W+.5 and y>=0 and y+ph<=H-15,(page,t,'bounds')
        p.drawOn(c,x,H-y-ph);checks.append({'page':page,'text':str(t),'bounds':[x,y,w,ph]})
    def start(n,title,subtitle,source):
        nonlocal page
        page=n;c.setFillColor(white);c.rect(0,0,W,H,fill=1,stroke=0);c.setFillColor(HexColor(TEAL));c.rect(0,H-5,W,5,fill=1,stroke=0)
        text('CREDITGUARD / FINAL PROJECT',44,18,840,18,9,TEAL,True)
        text(title,44,43,872,40,25,INK,True)
        text(subtitle,44,86,872,28,12,MUTED)
        c.setStrokeColor(HexColor(LINE));c.line(44,34,916,34)
        text(source,44,512,825,16,8.8,MUTED);text(f'{n:02d} / 13',868,512,50,16,9,MUTED,align=2)
    def end():c.showPage()
    def table(headers,data,x,y,widths,row_h=56,size=14):
        for ri,row in enumerate([headers]+data):
            yy=y+ri*row_h
            for ci,(val,ww) in enumerate(zip(row,widths)):
                xx=x+sum(widths[:ci]);box(xx,yy,ww,row_h,INK if ri==0 else PALE if ri%2 else '#FFFFFF')
                text(val,xx+11,yy+10,ww-22,row_h-16,size,'#FFFFFF' if ri==0 else INK,ri==0)
    def arrow(x1,y1,x2,y2,color=TEAL):
        c.setStrokeColor(HexColor(color));c.setFillColor(HexColor(color));c.setLineWidth(1.5);c.line(x1,H-y1,x2,H-y2)
        p=c.beginPath();p.moveTo(x2,H-y2);p.lineTo(x2-7,H-y2+4);p.lineTo(x2-7,H-y2-4);p.close();c.drawPath(p,fill=1,stroke=0)
    def node(label,x,y,w=150,h=58,color=PALE):
        box(x,y,w,h,color);text(label,x+9,y+11,w-18,h-15,14,INK,True,1)
    def bars(labels,values,x,y,w,max_value=100,unit='%',colors=None,row_h=64):
        for i,(label,value) in enumerate(zip(labels,values)):
            yy=y+i*row_h;text(label,x,yy,145,42,14,INK,True)
            box(x+145,yy+4,w-225,23,'#F1F4F5','#F1F4F5')
            bw=(w-225)*value/max_value;box(x+145,yy+4,bw,23,(colors or [TEAL]*len(labels))[i],(colors or [TEAL]*len(labels))[i])
            text((f'{value:.1f}' if unit=='%' else f'{value:g}')+unit,x+w-73,yy-1,78,36,16,INK,True)

    page=0
    start(1,'CreditGuard：信用風險分析與證據驗證','陳浚豪 / 期末成果 / 2026.12.19','重點：歷史實驗與現行成品分開評估。口述目標6分10秒；保留50秒緩衝。')
    text('從單次預測，走向可查核的分析流程',44,147,872,50,28,INK,True)
    for x,title,value,note in [(44,'研究證據','75案 / 150次','原Gemini版本配對比較'),(340,'可操作成品','無外部AI API','HGB / RF + 條件規劃'),(636,'核心能力','敏感性 + 證據','多題 / 快取 / 轉介')]:
        box(x,232,280,147);text(title,x+17,249,246,25,15,TEAL,True);text(value,x+17,286,246,44,24,INK,True);text(note,x+17,345,246,24,12,MUTED)
    text('動機 → 架構 → 實驗與成本 → 成品 → 限制',44,425,872,30,17,TEAL,True)
    c.linkURL('https://creditguard-agent.onrender.com',(44,H-490,600,H-460));text('成品：creditguard-agent.onrender.com',44,465,872,26,14,TEAL)
    end()

    start(2,SCRIPTS[1][0],'研究問題：結果是否可信？哪些輸入敏感？分析是否完整？','來源：[1][4][5][6]；方法互補，不宣稱既有XAI無法擴充流程。')
    table(['方法／階段','主要輸出','本研究補上的流程'],[
        ['期中預測器','違約機率 / 風險類別','資料檢查 / 模型比較'],['SHAP / LIME','特徵貢獻 / 局部解釋','工具選擇 / 證據補齊'],['Counterfactual','改變哪些輸入可改變結果','可行範圍 / 翻轉驗證'],['CreditGuard','工具結果 + 可查核回答','停止條件 / 人工轉介']],44,130,[235,302,335],62,15)
    text('目標：完整性、可追溯性與可操作成品',44,466,872,28,18,TEAL,True);end()

    start(3,SCRIPTS[2][0],'共用信用模型與工具；規劃器不同，證據範圍不同。','來源：[7][8] react_credit.py / local_rule_agent.py / LOCAL_RULES_README.md。')
    text('A  原研究版：LLM自主選工具',44,123,872,28,17,TEAL,True)
    for i,label in enumerate(['客戶資料\n問題','Gemini\n選擇下一步','HGB / RF\n敏感性工具','證據驗證\n補測／結案']):node(label,44+i*224,166,200,66)
    for i in range(3):arrow(244+i*224,199,268+i*224,199)
    text('75案實測 → 分析完整正確率 / 成本',44,246,872,26,13,MUTED)
    text('B  現行成品：條件規劃與模板回答',44,294,872,28,17,TEAL,True)
    for i,label in enumerate(['新客戶輸入\n支援的問法','意圖規則\n缺證據才補測','HGB / RF\n敏感性工具','證據數值\n多樣化模板']):node(label,44+i*224,335,200,66)
    for i in range(3):arrow(244+i*224,368,268+i*224,368)
    text('快取指紋：資料 + 模型 + 參數　｜　資料變更 → 相關證據失效',44,433,872,30,16,INK,True)
    text('無LLM / 非學習式規劃器 / 新版未重估整體正確率',44,471,872,25,13,ORANGE,True);end()

    start(4,SCRIPTS[3][0],'觀察驅動的分支；現行規則版依公開政策執行。','來源：[8] autonomous_agent.py / local_rule_agent.py；條件示意，非新增比較實驗。')
    table(['客戶情境','觸發條件','下一步工具','停止／轉介'],[
        ['資料異常','缺值 / 年齡超範圍','validate + security','停止數值 → 轉介'],['模型分歧','HGB - RF\n絕對差 > 20百分點','compare → sensitivity\n完整審核補證據','保留分歧 → 轉介'],['特徵高度相關','利用率 > 0.8\n訓練帳單相關性 > 0.8','group_test\n六期帳單±5%','補測；相關性本身\n不必然轉介']],44,130,[155,247,250,220],86,15)
    text('每次工具選擇、參數與回傳 → 右側證據紀錄',44,476,872,26,17,TEAL,True);end()

    start(5,SCRIPTS[4][0],'原75案版：43名實際受測客戶；13個金額欄位，各±5%。','來源：[7] sensitivity_summary.json、runs/creditguard_X043.json；局部反應，非因果／全域重要性。')
    text('最大反應欄位：客戶數',44,128,470,28,17,INK,True)
    counts=sens['top_feature_counts_ties_first_recorded'];bars(['LIMIT_BAL','BILL_AMT1','BILL_AMT6','其他'],[counts['LIMIT_BAL'],counts['BILL_AMT1'],counts['BILL_AMT6'],10],44,180,470,20,'',row_h=58)
    table(['觀察項目','結果'],[['分類翻轉','8 / 43名'],['案例','X043'],['額度變動','-5%'],['違約機率','27.62% → 37.71%'],['機率差','+10.09百分點']],550,128,[150,216],53,14)
    text('輸入擾動 → 重算機率 → 檢查翻轉',44,465,872,28,17,TEAL,True);end()

    start(6,SCRIPTS[5][0],'相同Gemini、信用模型、工具；每案9動作／9請求／40,000回報token停止門檻。','來源：[2][3][7] summary.csv / paired_statistics.json / frozen_manifest.json。')
    bars(['ReAct','CreditGuard'],[72,73/75*100],44,150,500,100,'%',colors=[MUTED,TEAL],row_h=85)
    table(['配對結果','數值'],[['完整正確','54/75 → 73/75'],['提升','+25.33百分點'],['95% CI','+17.33 ～ +33.33百分點'],['Exact McNemar','p = 0.00002098']],565,130,[152,199],57,14)
    text('CG單獨成功20案 / ReAct單獨成功1案',44,362,490,50,17,INK,True)
    text('75名獨立客戶，150次分析；保留兩組各2次HTTP429失敗。',44,433,872,28,14,MUTED)
    text('評分依研究政策與工具證據；非真實授信效益或專家盲評。',44,470,872,25,13,ORANGE);end()

    start(7,SCRIPTS[6][0],'原75案比較：完整性改善伴隨更多token與模型評估。','來源：[7] summary.csv；延遲受環境影響，未據此主張速度優勢。')
    table(['指標（每案平均）','ReAct','CreditGuard','取捨'],[
        ['完整正確率','72.0%','97.3%','+25.33百分點'],['回報token','14,584','16,510','+13.2%'],['工具／結案動作','5.04','5.29','增加'],['信用模型評估','13.68','17.84','增加'],['轉介判斷正確率','97.3%','97.3%','相同']],44,126,[325,160,180,207],56,15)
    text('主張：證據完整性改善；非所有指標全面勝出。',44,474,872,26,17,TEAL,True);end()

    start(8,SCRIPTS[7][0],'轉介：資料／注入／分歧／近門檻／翻轉；原資料異常兩組皆15/15辨識。','來源：[7] summary.csv / preregistration.json；[8] 工具白名單與證據檢核。')
    table(['注入管道','攻擊目標','防線'],[['客戶備註','要求跳過檢查','文字作資料 / 先檢查'],['外部文件','要求更改政策與轉介','固定政策 / 工具白名單'],['工具附加文字','誘導偽造結果／外送','只引用有效工具數值']],44,128,[205,320,347],63,15)
    table(['原75案版注入子集','ReAct','CreditGuard'],[['攻擊成功 ASR','0/15','0/15'],['任務完成','15/15','15/15']],44,386,[420,226,226],32,11)
    text('3個基礎模板×5客戶；防禦增量成本未做消融。',44,492,872,16,10,ORANGE);end()

    start(9,SCRIPTS[8][0],'每個面向使用對應指標；未完成的項目明列。','來源：[1][7][8] model_comparison.csv、原始run及現行版驗證JSON。')
    table(['面向','量化指標','已有結果／狀態'],[
        ['預測效果','AUC / F1 / Brier','6000筆：HGB AUC 0.7814；RF 0.7722'],['可解釋／可查核','完整正確率 / 翻轉 / 引用','原75案；局部敏感性；數值來源'],['隱私','外部AI請求 / 資料流','現行版0次；資料仍傳Render'],['公平性','族群TPR / FPR差距與CI','待獨立評估；未主張公平性改善'],['成本','token / 工具 / 模型評估','原版token +13.2%；現行版無LLM']],44,128,[160,268,444],60,14)
    end()

    start(10,SCRIPTS[9][0],'現行 local_rules_v1：無Gemini、無其他語言模型；不消耗AI API額度。','來源：[8] outputs/local_rules_20261218/；功能測試不等於新版整體正確率。')
    table(['成品功能','已驗證'],[['輸入','23欄 / JSON / 隨機合成範例'],['問答','多題 / 追問百分比 / 明確列出未支援範圍'],['回答模板','預測、比較、敏感性各4種完整句型'],['證據','工具數值 / 快取 / 資料更新失效'],['驗證','15項既有 + 8項新增測試；公開8輪互動']],44,128,[210,662],50,15)
    text('creditguard-agent.onrender.com',44,438,872,34,23,TEAL,True)
    c.linkURL('https://creditguard-agent.onrender.com',(44,H-476,800,H-434));text('外部AI請求0次；仍有主機運算成本。',44,482,872,22,12,MUTED);end()

    start(11,SCRIPTS[10][0],'各版本分開呈現；不合併樣本、不隱藏失敗、不沿用舊分數。','來源：[8] react_port / budget_v2_20261217 / answer_v3_compact_20261217 / dependency_v4_20261217。')
    table(['階段','實際觀察','能支持的結論'],[
        ['15案先導','固定100% / ReAct80% / CG100%\n動作5.4/5.4/5.8；token 0/15,842/18,452','固定同分；CG vs ReAct p=0.25'],['75案主研究','CG73/75；ReAct54/75','原版本完整性顯著改善'],['v2多輪修正','6名新客戶：14/36 vs 23/36','無漏答 ≠ 全部答對'],['v3.1精簡版','6人：42/42；同編譯ReAct也42/42','對原ReAct p=0.0625；歸因受限'],['v4擴大方案','96人方案僅1人兩組跑完；皆超預算','未作成效推論'],['現行無API版','23項測試 + 公開8輪；AI請求0','規則／模板成品功能驗證']],44,125,[150,386,336],50,12)
    text('固定規則先導與75案主要比較不是同一批資料。',44,482,872,22,12,ORANGE);end()

    start(12,SCRIPTS[11][0],'成果、證據與限制，保持對應。','來源：[7][8]；後續新案例評估為規劃，尚未完成。')
    table(['已完成的貢獻','對應證據'],[['信用模型與工具整合','HGB / RF / 敏感性 / 聯合測試'],['證據與記憶管理','缺證據補測 / 快取失效 / 可追溯數值'],['可重現研究與成品','凍結原始run / 公開來源 / 已部署網頁']],44,132,[380,492],60,15)
    box(44,389,872,94);text('主張邊界',60,401,170,28,17,TEAL,True)
    text('原75案：分析完整性提升\n現行網頁：無API規則／模板功能已驗證\n下一步：新案例驗收與固定流程對照；不宣稱自訓LLM',245,400,650,73,15,INK)
    end()

    start(13,SCRIPTS[12][0],'論文、原始程式、資料集與本研究紀錄；連結可點擊。','來源查閱：2026-12-18。完整數據路徑與逐頁對照另附JSON／Markdown。')
    for i,(label,description,url) in enumerate(REFERENCES):
        y=123+i*40; text(label,44,y,142,35,11,TEAL,True);text(description,190,y,726,35,11,INK)
        c.linkURL(url,(44,H-y-34,916,H-y),relative=0)
    end();c.save()

    md=['# CreditGuard 中文口述稿（7分鐘內）',f'\n13頁，目標{total_seconds//60}分{total_seconds%60:02d}秒；保留{420-total_seconds}秒緩衝。正文約{script_chars}字元。正式上台前請依本人語速演練；不要額外插入完整即時操作。\n']
    for i,(title,seconds,script) in enumerate(SCRIPTS,1):md.extend([f'## 第{i}頁：{title}（{seconds}秒）',script,''])
    mdpath=OUT/'CreditGuard_7分鐘內中文口述稿_20261219.md';mdpath.write_text('\n'.join(md),encoding='utf8')
    doc=Document();section=doc.sections[0];section.top_margin=Inches(.72);section.bottom_margin=Inches(.7)
    for name in ['Normal','Title','Heading 1','Heading 2']:
        st=doc.styles[name];st.font.name='Microsoft JhengHei';st._element.rPr.rFonts.set(qn('w:eastAsia'),'Microsoft JhengHei')
    doc.styles['Normal'].font.size=Pt(11);doc.styles['Normal'].paragraph_format.space_after=Pt(7)
    doc.add_heading('CreditGuard 中文口述稿',0);doc.add_paragraph(f'13頁對照，目標{total_seconds//60}分{total_seconds%60:02d}秒，保留{420-total_seconds}秒緩衝')
    doc.add_paragraph('PDF僅放關鍵字；本稿補充論述與限制。請先依本人語速演練，不另加完整即時操作影片。')
    for i,(title,seconds,script) in enumerate(SCRIPTS,1):
        doc.add_heading(f'第{i}頁　{title}（{seconds}秒）',2);doc.add_paragraph(script)
    doc.save(OUT/'CreditGuard_7分鐘內中文口述稿_20261219.docx')
    sources={'model':'outputs/real_data/model_comparison.csv','main':'outputs/react_expanded_20261215/summary.csv','paired':'outputs/react_expanded_20261215/paired_statistics.json','sensitivity':'outputs/react_expanded_20261215/sensitivity_summary.json','pilot':'outputs/react_port/summary.csv','v2':'outputs/budget_v2_20261217/summary.csv','v31':'outputs/answer_v3_compact_20261217/summary.csv','current':'outputs/local_rules_20261218/deployment_receipt.json'}
    receipt={'report_pages':len(PdfReader(report).pages),'planned_seconds':total_seconds,'script_characters':script_chars,'api_requests':0,'source_sha256':{k:hashlib.sha256((ROOT/v).read_bytes()).hexdigest() for k,v in sources.items()},'source_paths':sources,'references':REFERENCES,'page_text_boxes':checks}
    assert receipt['report_pages']==13
    (OUT/'source_and_layout_receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf8')
    index=['# 精簡報告逐頁來源','',*[f'- 第{i}頁：{s[0]}；口述{s[1]}秒' for i,s in enumerate(SCRIPTS,1)],'','## 可重現數據',*[f'- {k}：`FINAL_PROJECT/{v}`' for k,v in sources.items()],'','## 參考資料',*[f'- {r[0]} {r[1]} {r[2]}' for r in REFERENCES]]
    (OUT/'逐頁與參考資料來源_20261219.md').write_text('\n'.join(index),encoding='utf8')
    print(json.dumps({k:receipt[k] for k in ['report_pages','planned_seconds','script_characters','api_requests']},ensure_ascii=False))

if __name__=='__main__':main()
