# 原75案主結果交付版

## 應交付的文件

- 報告：outputs/final_75_main_20261217/CreditGuard_期末報告_75案主結果_20261217.docx及同名PDF，共33頁。
- 簡報：../outputs/final_presentation_75_main_20261217/CreditGuard_期末簡報_75案主結果_20261217.pptx及同名PDF，共13頁。原生表格12個、可編輯圖表4個，含來源備忘稿。
- 口述稿：同簡報資料夾，CreditGuard_6分鐘中文口述稿_75案主結果_20261217.docx／pdf／md。按頁配置330秒，約1351字元，實際請計時排練。
- 參考資料：同資料夾的CreditGuard_參考資料與數據對照_75案主結果_20261217.md。Word與簡報各自使用獨立、文件內一致的編號。

## 簡報閱讀順序

1封面；2動機；3公開ReAct來源與流程；4相同條件的75案實驗；5真實自主軌跡；6敏感性；7主要統計結果；8六情境描述性拆解；9成本取捨；10新版測試限制；11人工與安全範圍；12研究貢獻；13參考資料。

## 報告主張

在預先固定的75名信用分析挑戰案例中，原版CreditGuard以相同Gemini、工具與共同預算，相對公開ReAct方法的任務移植基準提高完整分析成功率。ReAct54/75、CG73/75，差25.33個百分點，雙尾exact McNemar p=0.0000209808，95%分層配對bootstrap區間17.33至33.33個百分點。完整分析包括決策、問題代碼、機率及必要工具證據，包含程式驗證的作用，並非違約預測Accuracy或純LLM推理提升。

平均token14583.64／16509.733333（CG多13.2%）；轉介正確率均97.3%。模型分歧及臨界的拆解是描述性，不能另稱已達情境顯著。成本、平手與失敗案例完整保留，非全面優於公開Agent或所有ReAct實作。

## 新版限制

v2的6名新客戶嚴格通過CG14/36、ReAct23/36；v3的12名新客戶CG84/84，但7/12段token超額；v3.1另6人CG42/42、ReAct28/42，配對p=0.0625，未達0.05，相同編譯層ReAct離線控制亦42/42。v4原96人方案已停止，僅同一名客戶兩組完成且皆超預算，未作推論。這些結果與75案不合併，不能將原版勝利轉稱最新版規劃能力優勢。

## 來源與重現

- 公開ReAct論文：https://arxiv.org/abs/2210.03629
- 作者固定程式：https://github.com/ysymyth/ReAct/blob/6bdb3a1fd38b8188fc7ba4102969fe483df8fdc9/hotpotqa.ipynb
- 原75案完整證據：outputs/react_expanded_20261215/，preregistration、frozen_manifest、summary、paired_statistics、scenario_breakdown、verification_events、sensitivity_summary、audit及150份runs。
- 原始工具軌跡與參數、775次模型行動對應、21次驗證拒絕、8個欄位修正均有保存；原15案固定規則與消融不冒稱75案的四組比較。
- 本次編輯：prepare_75_main_materials.py、finalize_75_main.py及../work/final-deck-75-main-20261217/。原實驗程式與數據未改，本次API新增請求為0。

## 版面驗證

33頁報告以Microsoft Word匯出PDF，再以Poppler逐頁檢查；13頁簡報以Microsoft PowerPoint原生開啟、匯出PNG／PDF並逐頁檢查，代表性原生表格編輯、儲存重開及圖表縮放測試通過。口述稿另匯出3頁PDF檢查。詳見outputs/final_75_main_20261217/final_review.json及工作目錄的PowerPoint檢查收據。
