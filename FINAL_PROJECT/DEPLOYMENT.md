# 即時Agent與跨主機部署

> 現行網頁為無API的條件規劃與模板回答版本，不需Gemini金鑰。請先閱讀 [LOCAL_RULES_README.md](LOCAL_RULES_README.md)。下方Gemini互動版的設定與驗證為歷史紀錄；原75案統計不套用現行版。


已建立的公開服務：https://creditguard-agent.onrender.com 。訪客不需安裝Python、金鑰或密碼；Render後端獨立於本機執行。服務設定與免費主機限制見[RENDER_DEPLOYMENT.md](RENDER_DEPLOYMENT.md)，驗證收據在`outputs/public_deployment_20261218/`。下列本機、Docker與區網步驟供自行重現或另行部署。

互動應用版提供23欄客戶表單／JSON上傳、自由提問、多題與多輪追問。Gemini實際選工具，服務執行保存的HGB／RF及敏感性計算，回覆附有效證據。數值卡片由工具JSON路徑取值，資料更新會使相關快取失效。此應用介面不是原75案的固定版本，不能沿用原97.3%作為互動版正確率。

## 本機啟動

在FINAL_PROJECT內，以Python3.12建立自己的環境：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-react-lock.txt
.\.venv\Scripts\python.exe serve_agent.py
```

開啟 http://127.0.0.1:8765/ 。可在右側輸入自己的Gemini API金鑰；若已設定伺服器環境變數GEMINI_API_KEY，可留空。介面本身不會把金鑰寫入程式、記錄或瀏覽器儲存空間。沒有金鑰、遇到429或逾時時會明確顯示錯誤，不改用歷史答案。

若只有一般python命令，確認它是已安裝鎖定依賴的Python3.12後，使用 `python serve_agent.py`。macOS／Linux可用 `python3.12 -m venv .venv` 及 `.venv/bin/python`；已驗證Windows本機與Linux Docker容器建置、15項離線測試及512MB限制下的真實模型推論；macOS尚未實測。

## 在其他主機部署Docker

1. 在目的主機安裝Docker及Compose，下載完整GitHub倉庫，進入FINAL_PROJECT。
2. 將.env.example複製為.env，於目的主機填入自己的Gemini金鑰及足夠長的服務存取密碼。不要把.env上傳GitHub。
3. 執行：

```sh
docker compose up --build -d
```

4. 使用者開啟 `http://目的主機IP:8765/`，在右側輸入服務存取密碼，再載入範例、輸入客戶資料或提問。若伺服器已配置Gemini金鑰，不需要每位使用者另輸入金鑰。
5. 對外網際網路使用時，以目的主機的HTTPS反向代理連接服務，限制允許的使用者與網路；8765是應用程式連接埠，不會自動取得網域或公開網址。GitHub保存程式，不會替你執行Python後端。

Dockerfile只複製應用、模型、必要資料與介面，沒有C盤、Codex路徑或本機使用者名稱。服務以非root帳號執行，綁定0.0.0.0時預設必須配置CREDITGUARD_ACCESS_TOKEN；明確允許無訪客密碼的公開展示則設定CREDITGUARD_PUBLIC_DEMO=1並清空存取密碼，見Render設定。對話存在該服務進程記憶體，重啟後需重建；雲端金鑰在Render環境變數管理，不隨對話下載或寫入倉庫。

## 同區網直接連線

在已安裝上述依賴的主機設定環境變數CREDITGUARD_ACCESS_TOKEN，再執行：

```powershell
python serve_agent.py --host 0.0.0.0 --port 8765
```

其他電腦開啟 `http://該主機的區網IP:8765/`。需要目的主機開機、服務運行且防火牆允許該連接埠；這些取決於你的目的主機設定，程式不會自行開放防火牆或建立公網通道。

## 介面操作與本人錄影

1. 載入範例，或上傳23欄客戶JSON；可直接改授信額度、繳款狀態、帳單與付款金額。
2. 按「執行完整審核」，或在對話區輸入自己的問題。建議先問機率，再問模型差距與敏感性，以觀察工具選擇。
3. 查看右側Gemini選擇的工具、參數、實際回傳與驗證退回。回答中的數值卡片會標出工具與JSON路徑。
4. 修改一個欄位再追問，右側會顯示哪些舊證據失效或被保留。可一次分行輸入至多8個問題。
5. 由本人使用慣用工具錄製瀏覽器視窗。原口述稿約5分30秒，若總時長限制6分鐘，可用約25秒實際操作取代簡報第5頁講解；完整錄影另交，不要直接加在原口述稿之後。

「查看原75案實測重播」是分開的replay.html，標明歷史紀錄，不是即時Agent。沒有實際錄製完成的影片時，報告不得寫成已完成錄影。

## 限制與驗證

每輪最多12次生成請求、20000回報token停止門檻；最後一請求可能超額，超額不標示完成。一次只執行一個模型工作，其他請求會收到忙碌訊息。停止按鈕會阻止下一步，目前網路請求仍需等待回應或逾時（本機45秒、公開模式90秒）。

工具限於信用分析，不能任意執行程式、核准授信、存取第三方帳戶或回答未提供的即時外部資訊。文字解釋由Gemini生成；引用路徑與數值卡片可查核，但不保證所有自然語言結論皆正確。完整審核受證據檢查約束，仍應由人工判讀。
