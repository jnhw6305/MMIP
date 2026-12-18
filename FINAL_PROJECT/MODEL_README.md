# 模型、Agent與跨主機重現

> 現行網頁為無API的條件規劃與模板回答版本，不需Gemini金鑰。請先閱讀 [LOCAL_RULES_README.md](LOCAL_RULES_README.md)。下方Gemini互動版的設定與驗證為歷史紀錄；原75案統計不套用現行版。


## 三種使用方式

|目的|開啟方式|需要什麼|
|---|---|---|
|檢查原75案結果|`python reproduce_saved_results.py`|Python標準函式庫，無API|
|真正輸入資料與對話|`python serve_agent.py`，瀏覽器連到服務網址|Python3.12、鎖定ML套件、HGB／RF權重、Gemini金鑰|
|查看歷史工具軌跡|`demo/replay.html`|瀏覽器，不是即時Agent|

公開服務：https://creditguard-agent.onrender.com 。訪客不需安裝程式或提供自己的Gemini金鑰；Python模型與Gemini請求由Render後端處理。GitHub保存原始碼與研究證據，並非此即時後端的執行主機。使用者已確認介面並授權公開部署。部署與錄影操作見[DEPLOYMENT.md](DEPLOYMENT.md)。

## 模型使用與來源

底層分類演算法是scikit-learn的Logistic Regression、Random Forest與HistGradientBoosting，並非自行發明新分類器。自製部分包括11個信用行為特徵、選模／門檻切分、工具調度、證據驗證與逐題編譯。

|檔案|用途|
|---|---|
|outputs/real_data/creditguard_selected.joblib|依開發選模集選定的HGB_domain_15，主預測器|
|outputs/real_data/RF_midterm.joblib|在完整資料上重訓的期中設定RF，供模型分歧比較|
|outputs/real_data/HGB_raw_7.joblib|原始特徵HGB消融|
|outputs/real_data/HGB_domain_15.joblib|領域特徵HGB，與selected對應|
|outputs/real_data/LR.joblib|真實資料模型比較用LR|
|model.json|期中匯出的LR參數，僅舊原型使用，不是75案主模型|

UCI Default of Credit Card Clients完整資料30,000筆，23個輸入。來源：https://doi.org/10.24432/C55S3H 。本地uci_credit_full.csv的SHA256為45bcf4df62ff2e237a74eb155cabfb4bbbc171219a0637daef44fdad07503dd0。訓練19,200筆、選模2,400筆、門檻2,400筆、測試6,000筆；逐筆切分在split_manifest.csv，原期中報告將兩個開發子集合稱4,800筆。模型類別、超參數及所有隨機種子見train_improved.py。

11個行為特徵：delay_count、delay_max、delay_recent_change、delay_mean、bill_trend、bill_volatility、mean_utilization、recent_utilization、payment_coverage、recent_coverage、zero_payment_count。所有特徵均逐列計算，不讀取標籤。

HGB F1門檻為0.33；正式比較及部署使用保存模型中的thresholds['f1']，不要自行換門檻後沿用舊分數。6000筆預測器測試AUC為HGB0.7814、RF0.7722；RF重訓與期中既有結果略有差異，資料來源與門檻條件分開呈現。

## 安裝

```powershell
git clone https://github.com/jnhw6305/MMIP.git
cd MMIP/FINAL_PROJECT
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-react-lock.txt
```

原正式環境：CPython3.12.10、numpy2.5.4、pandas3.0.6、scipy1.18.1、scikit-learn1.9.1、joblib1.6.0、threadpoolctl3.7.0。權重使用joblib，應搭配相同scikit-learn版本，只載入本專案自行訓練且雜湊吻合的檔案。另已通過Linux Docker建置、15項離線測試及512MB限制下的真實模型預測核對；GitHub Actions run 50264880235。此部署檢查不等於重新進行原75案LLM比較。

## 新客戶分析

example_customer.json提供完整23欄示例。可以傳純record物件，或包含record、customer_note、external_document的外層物件。

```powershell
.\.venv\Scripts\python.exe analyze_customer.py --mode fixed --input outputs/real_data/example_customer.json
```

fixed只執行本機固定工具流程，**不是LLM自主Agent**。若要原75案版本的CreditGuard自主選工具，先將自己的Gemini金鑰放在目前進程的GEMINI_API_KEY環境變數，再執行：

```powershell
.\.venv\Scripts\python.exe analyze_customer.py --mode creditguard --input outputs/real_data/example_customer.json
```

--mode react可執行公開方法的信用任務移植基準。API會消耗使用者額度，服務版本與輸出可能改變；不可把新執行混入原75案。輸出預設outputs/new_customer/result.json，不覆寫正式結果。可用--output另存。

## 離線重現

```powershell
python reproduce_saved_results.py
.\.venv\Scripts\python.exe reproduce_saved_results.py --full
```

第一個指令不用ML套件，從150份原始run重新評分，核對12項凍結檔案／權重雜湊、75對結果、成本及exact McNemar。第二個使用原NumPy／SciPy程式，在reproduced/main75/full另重算20,000次分層配對bootstrap及exact二項區間，已在本機確認與保存結果完全一致。兩者都不呼叫API，不覆寫原始證據。

原始推論與重新訓練是不同層級的重現。若要重新訓練，使用：

```powershell
.\.venv\Scripts\python.exe retrain_models.py
```

預設寫到reproduced/retrained_models，保留正式權重。即使預測與種子一致，訓練時間等metadata可能讓二進位雜湊不同；正式75案以原權重雜湊為準。不要直接對正式目錄執行train_improved.py覆寫模型。

## 版本隔離

原75案固定程式在react_credit.py、autonomous_agent.py、benchmark_autonomous.py、benchmark_expanded.py、train_improved.py。此五檔的凍結雜湊保持不變。

即時介面是live_agent.py及serve_agent.py的新應用adapter，改用JSON工具決策、逐題回答與數值引用卡片，允許任意新客戶與多輪資料修改；不是原75案的分數重現。歷史v2／v3／v3.1／v4測試也各自保留，詳見[EXPERIMENT_EVOLUTION.md](EXPERIMENT_EVOLUTION.md)。
