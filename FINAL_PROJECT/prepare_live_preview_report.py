"""Append the interactive demo appendix without changing the frozen main report."""
import hashlib
import json
from pathlib import Path

from docx import Document
from docx.shared import Inches, Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'outputs/final_75_main_20261217/CreditGuard_期末報告_75案主結果_20261217.docx'
OUT = ROOT / 'outputs/live_preview_20261218'
TARGET = OUT / 'CreditGuard_期末報告_75案主結果_含互動展示_20261218.docx'

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    OUT.mkdir(exist_ok=True)
    before = digest(SOURCE)
    doc = Document(SOURCE)
    source_body = [p.xml for p in doc.element.body if p.tag != qn('w:sectPr')]
    doc.add_page_break()
    doc.add_heading('附錄 C：即時互動 Agent 成品展示', level=1)
    doc.add_paragraph('本成品讓使用者輸入新客戶資料、自由提問與多輪追問，再由 Gemini 選擇工具並讀取真實模型結果。原 75 案實驗維持不變；本附錄僅記錄新增應用介面的功能與操作。')
    doc.add_heading('C.1 輸入、對話與可查核證據', level=2)
    doc.add_paragraph('客戶資料 → 問題與有效證據 → Agent 選擇工具 → 實際執行 → 檢查回答與引用 → 回覆或繼續取證')
    doc.add_picture(str(ROOT / 'demo/screenshots/live_real_followup.png'), width=Inches(6.5))
    p = doc.add_paragraph('圖 C-1　即時應用介面。畫面呈現已完成的真實 Gemini 功能測試：先詢問違約機率，再追問兩模型差距；截圖未新增模型請求。', style='Caption')
    doc.add_paragraph('左欄可修改 23 個數值欄位或上傳 JSON；中欄可自行提問；右欄顯示本輪工具、快取、回傳證據及成本。數值卡片由目前有效的工具結果取值。修改輸入後，相關舊證據會失效。')
    doc.add_paragraph('目前審閱網址：http://127.0.0.1:8765/。此網址只限本機；對外部署須待使用者確認介面後進行。歷史實驗重播另置於 replay.html，不替代即時回答。')

    doc.add_page_break()
    doc.add_heading('C.2 展示流程、驗證與限制', level=2)
    doc.add_paragraph('建議由本人錄製瀏覽器視窗，先完成演練；尚未代錄影片。原口述稿約 5 分 30 秒，可用約 25 秒展示片段取代簡報第 5 頁講解，完整操作影片另附。')
    table = doc.add_table(rows=1, cols=3)
    table.style = 'Table Grid'
    for cell, value in zip(table.rows[0].cells, ['順序', '本人操作', '呈現的能力']):
        cell.text = value
    for values in [
        ('1', '載入範例並手動修改一個欄位', '使用新資料，並非僅選取歷史案例'),
        ('2', '問：目前違約機率是多少？', '資料與安全檢查、模型預測、證據回答'),
        ('3', '追問：HGB 與 RF 差距是多少？', '依新問題選工具，重用仍有效的證據'),
        ('4', '修改額度後，再問新的機率', '資料變更使舊預測失效並重新計算'),
        ('5', '視時間補問敏感性或完整審核', '選擇測試變數與幅度，檢查結案證據'),
    ]:
        for cell, value in zip(table.add_row().cells, values):
            cell.text = value
    doc.add_heading('功能驗證紀錄（不作為比較研究樣本）', level=2)
    table = doc.add_table(rows=1, cols=4)
    table.style = 'Table Grid'
    for cell, value in zip(table.rows[0].cells, ['測試', '模型請求', '回報 token', '結果']):
        cell.text = value
    for values in [
        ('初次限額測試', '5', '5,388', '未回答；達測試預算，保留失敗紀錄'),
        ('修正選工具範圍：機率問題', '4', '4,535', '完成；檢查、預測、回覆'),
        ('同對話追問：兩模型差距', '2', '3,055', '完成；新增比較與回覆，沿用有效證據'),
    ]:
        for cell, value in zip(table.add_row().cells, values):
            cell.text = value
    doc.add_paragraph('以上共 11 次真實請求。另有 10 項 Agent 邏輯測試及 4 項 HTTP 介面測試通過；使用模擬供應端檢查流程，不能代替真實模型正確率評估。資料變更的快取失效目前由離線測試驗證，未增加真實 API 比較實驗。')
    doc.add_heading('使用限制與資料來源', level=2)
    doc.add_paragraph('互動應用版未納入原 75 案統計，不宣稱繼承 97.3% 分析完整率。每輪最多 12 次模型請求，20,000 回報 token 為停止門檻；單次回應仍可能跨過門檻。額度不足、逾時或預算耗盡會明示未完成，不用歷史答案替代，也不保證所有長對話均能完成。文字說明仍需人工查核。')
    doc.add_paragraph('可重現來源：FINAL_PROJECT/live_agent.py、serve_agent.py、demo/、tests/test_live_agent.py、tests/test_live_server.py；操作：demo/LIVE_OPERATION.md；真實功能紀錄：outputs/live_app_validation/real_smoke.json 及 real_smoke_after_scope_fix.json。原研究資料來源與 ReAct 出處沿用主文參考文獻 [14]–[16]。')
    for table in doc.tables[-2:]:
        table.autofit = False
        widths = [0.45, 2.85, 3.2] if len(table.columns) == 3 else [2.2, 0.75, 0.95, 2.6]
        for row in table.rows:
            for cell, width in zip(row.cells, widths):
                cell.width = Inches(width)
                for para in cell.paragraphs:
                    para.paragraph_format.space_after = Pt(4)
                    for run in para.runs:
                        run.font.size = Pt(9)
        header = OxmlElement('w:tblHeader')
        table.rows[0]._tr.get_or_add_trPr().append(header)
    assert source_body == [p.xml for p in doc.element.body if p.tag != qn('w:sectPr')][:len(source_body)]
    doc.save(TARGET)
    assert digest(SOURCE) == before
    (OUT / 'source_receipt.json').write_text(json.dumps({'source':str(SOURCE),'source_sha256':before,'original_body_preserved':True,'target':str(TARGET),'api_requests_by_builder':0,'recording_created':False,'publicly_deployed':False},ensure_ascii=False,indent=2),encoding='utf8')
    print(TARGET)

if __name__ == '__main__':
    main()
