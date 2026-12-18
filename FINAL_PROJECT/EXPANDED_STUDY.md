# 75名新客戶的固定樣本驗證

主題：在與15案先導相同的模型、工具、各組提示及每案預算下，比較ReAct與CreditGuard的分析完整性。

## 預先設定

- 75名未被先前Agent實驗使用的客戶，150次分析；先導15案不併入主要檢定。
- 六類情境各為先導的5倍；同一客戶兩組相鄰執行，先後次序平衡隨機化。
- 保留原Gemini、HGB與RF模型、ReAct來源commit、工具、兩個訓練示例、COMMON及DOMAIN提示。
- 兩組不是使用同一提示：ReAct使用COMMON，CreditGuard額外使用原DOMAIN；兩組各自提示相對先導不變。
- 每案9行動／9生成請求／40000token停止門檻；temperature=0、maxOutputTokens=700。
- 主要終點為完整分析成功，雙尾exact McNemar、alpha=.05；完成75對後才檢定，不因顯著提早停止。
- 差異區間為20000次分層配對bootstrap；另呈現雙方均完成的同案敏感性分析。
- 模型、策略、抽樣、提示、假設與程式雜湊已保存於preregistration.json及frozen_manifest.json。

N=75基於先導的discordance .20/0，規劃時允許反向discordance .02（淨差18百分點），預期功效約93.7%；若真實差異僅10百分點，功效約40.6%，不保證偵測小差異。

## 執行與重播

使用requirements-react-lock.txt的Python環境與既有GEMINI_API_KEY。

```powershell
python benchmark_expanded.py --prepare
python -m unittest discover -s tests -v
python benchmark_expanded.py --run
python benchmark_expanded.py --summarize
python expanded_outputs.py
python plot_expanded.py
```

已準備的實驗不會被--prepare覆寫；已保存run不會重跑。--summarize在150份紀錄未齊備時拒絕產生確認性p值。遇連續配額失敗會暫停，不改模型或付費方案。

正式輸出另存outputs/react_expanded_20261215，不修改outputs/react_port的15案結果。

## 結果與報告

- summary.csv：兩組主要成功率、個別exact區間及成本。
- paired_statistics.json：預先指定的主要檢定、差異區間及同案敏感性分析。
- paired_outcomes.csv：逐客戶配對成功／失敗。
- preregistration.json：先驗假設、固定樣本數、原始提示與預算。
- audit.json：程式／模型／案例雜湊、原生文字行動對應及驗證器重播。
- REPORT_SECTION.md、dashboard.html：更新結果與限制。
- expanded_comparison.png/svg、expanded_scenarios.png/svg：可放進簡報與報告的圖。
- CreditGuard_Final_Report_Expanded_20261215.docx/pdf：由原期末報告複本更新的完整報告，原檔保留。

## 推論範圍

即使p<.05，也只支持本次固定挑戰情境組合中的完整分析差異；不代表違約預測Accuracy提升、LLM自身推理變好或全面優於所有ReAct實作。Gold與驗證器遵循同一數值政策，尚無獨立專家標註；三個攻擊模板重複用於不同客戶，不當作15種新攻擊。

統計來源：

- https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html
- https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binomtest.html
- https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html

## 2026-12-16完成結果

150份紀錄已齊備：146次流程完成、4次原始每日配額失敗。原失敗未重跑，今天只執行其餘53次。

|指標|ReAct|CreditGuard|
|---|---:|---:|
|完整分析成功|54/75（72.0%）|73/75（97.3%）|
|轉介決策正確率|97.3%|97.3%|
|平均工具／案|5.04|5.29|
|平均回傳token／案|14,584|16,510|
|平均非節流耗時／案|16.06秒|14.76秒|

主要配對差+25.33百分點，分層配對bootstrap 95% CI [+17.33,+33.33]百分點，雙尾exact McNemar p=0.0000209808。雙方均完成的相同72案差+26.39百分點，p=0.0000038147；結論方向一致。不能把此結果當成違約Accuracy或全面Agent優越性。

CreditGuard平均token多13.2%；時間為單次描述性結果，不宣稱穩定速度優勢。三個注入模板的15案，兩組ASR皆0/15、任務完成皆15/15，未證明安全性相對優勢。

敏感性實測43案，每案13個金額欄位±5%，8案出現分類翻轉；已輸出sensitivity_evidence.csv與sensitivity_summary.json。這是已測客戶的局部模型反應，非全域重要性或因果效果。

模型／提示／工具／案例雜湊、775次實際行動來源、每案預算與驗證器重播均通過稽核。資料見outputs/react_expanded_20261215/audit.json。

16:05排程因憑證路徑錯誤停止；後續包裝進程另遇Windows DLL載入限制，尚未新增案例。直接執行已驗證的既有Python環境後，原設定續跑成功。這些基礎設施中斷不算新的Agent案例，也不會替換原4次API失敗。

完整離線重建結果（不再呼叫API）：

```powershell
python benchmark_expanded.py --summarize
python expanded_outputs.py
python plot_expanded.py
# update_final_doc.py使用內建python-docx環境，保留原Word報告並輸出更新複本。
```

## 2026-12-15配額暫停與排程歷史

當日已執行97/150次：93次流程正常結束，4次Google每日請求配額失敗；尚有53次未執行。這是工作量／服務狀態，不是分析正確率。依固定樣本方案，未產生中途確認性p值。

Google回傳本專案Gemini 3.1 Flash-Lite免費每日請求上限500。已取得使用者同意，用Windows工作排程器安排2026-12-16 16:05（Asia/Taipei）執行既有續跑程式。任務名稱CreditGuardExpanded20261216；只跑尚未執行的53次，4次失敗仍保留，原模型、工具、提示與預算不變。

金鑰以目前Windows使用者加密暫存於專案之外；讀入任務進程後即刪除磁碟密文，任務結束清除該進程環境。程式與排程參數不包含金鑰值。電腦需開機且使用者登入；若錯過時間，已設定可用時補執行。

續跑工作會依序完成統計、稽核、結果段落、圖表、Word/PDF及逐頁渲染。自動生成後狀態為pending_visual_review；仍需逐頁視覺核閱才能稱為最終驗證交付。

排程收據：outputs/react_expanded_20261215/schedule_receipt.json。
執行紀錄：outputs/react_expanded_20261215/scheduled_logs/。
工作狀態：outputs/react_expanded_20261215/scheduled_job_status.json。
