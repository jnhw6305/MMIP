# 期末交付：精簡圖表報告與7分鐘內口述稿

更新：2026-12-19。

- [正式無API網頁](https://creditguard-agent.onrender.com)
- [13頁圖表精簡報告PDF](deliverables/final_compact_20261219/CreditGuard_期末報告_圖表精簡版_20261219.pdf)
- [逐頁口述稿Word](deliverables/final_compact_20261219/CreditGuard_7分鐘內中文口述稿_20261219.docx)
- [逐頁口述稿PDF](deliverables/final_compact_20261219/CreditGuard_7分鐘內中文口述稿_20261219.pdf)
- [逐頁口述稿純文字](deliverables/final_compact_20261219/CreditGuard_7分鐘內中文口述稿_20261219.md)
- [逐頁與參考資料對照](deliverables/final_compact_20261219/逐頁與參考資料來源_20261219.md)

報告以表格、原生向量架構圖與長條圖呈現，敘述移至口述稿。口述正文1604字元，逐頁目標合計6分10秒，保留50秒緩衝；仍應依本人語速演練，不另插入完整即時操作。

## 版本與主張

原75案：相同Gemini、信用模型、工具與預算；CreditGuard完整正確73/75、ReAct54/75，exact McNemar p=0.00002098，平均token增加約13.2%。是公開ReAct方法的信用任務移植，不代表優於所有ReAct實作或所有指標。

現行網頁：local_rules_v1，無LLM、無Gemini API；HGB／RF、條件規劃與模板回答。15項既有測試、8項新增真實模型測試及公開8輪互動為功能驗證，不將原97.3%套用為現行版本正確率。固定規則先導同分、v2退步、v3.1同編譯組平手、v4停止與公平性／防禦成本尚待驗證均保留於報告。

## 重製報告

`prepare_compact_report.py`只讀保存的結果，不呼叫API。另安裝`requirements-report.txt`後執行`python prepare_compact_report.py --font /path/to/CJK-TrueType-font.ttf`。Windows預設使用Microsoft JhengHei；輸出位於`outputs/final_compact_20261219/`。口述稿PDF由Microsoft Word匯出；其他環境可自行匯出DOCX，但需重新檢查字體與分頁。

GitHub不包含版面檢查截圖。原始研究資料、模型權重及失敗紀錄保留；舊長篇報告屬歷史版本，這份13頁PDF為目前上台報告版本。
