# Render 公開部署

此部署保留已確認的即時介面、23欄手動／JSON輸入、隨機合成範例、多輪問題及實際Python模型工具。訪客不需安裝程式、Gemini金鑰或服務密碼。Gemini金鑰只設定在Render的秘密環境變數，不放進GitHub。

## 部署設定

| 欄位 | 設定 |
|---|---|
| 倉庫 | https://github.com/jnhw6305/MMIP |
| 分支 | main |
| 類型 | Web Service，Docker |
| Root directory | FINAL_PROJECT |
| Dockerfile | ./Dockerfile |
| Docker context | . |
| Region | Singapore |
| Plan | Free；未取得授權前不購買付費方案 |
| Health check | /api/health |
| 自動部署 | 關閉，完成檢查後手動部署 |

Blueprint檔位於`FINAL_PROJECT/render.yaml`。設定`GEMINI_API_KEY`為秘密值、`GEMINI_MODEL=gemini-3.1-flash-lite`、`CREDITGUARD_PUBLIC_DEMO=1`、`CREDITGUARD_DAILY_REQUEST_LIMIT=250`、`PORT=8765`，並清空`CREDITGUARD_ACCESS_TOKEN`。Render分配的正式網址以服務建立後回傳為準，不能事先推測或宣稱已可使用。

## 服務行為

每輪至多12次模型請求、20,000回報token停止門檻。整個服務每日UTC日期最多發起250次模型請求（包含失敗請求），達上限會明示停止，並非改用歷史回答。此計數在記憶體，服務重啟後會歸零，不是Gemini帳戶層級的硬額度。一次處理一件分析；閒置對話與已完成工作在後續請求時清除超過一小時的紀錄，重啟後不保留對話。

Free服務閒置15分鐘會休眠，下次開啟可能需約一分鐘啟動；休眠、重啟、部署會清除記憶體對話。上台前請先開啟並確認狀態。正式公開網址可獨立於本機運作；未完成實際部署前，本機預覽仍需要電腦開機。

## 部署後驗證

確認HTTPS首頁、`/api/health`、`/api/status`及載入隨機範例，再以一組合成資料執行機率問題與同對話模型比較。確認真實工具執行、引用、快取及請求成本；再以另一個沒有本機環境的瀏覽器工作階段驗證可用。僅在部署完成且驗證後記錄正式網址。驗證會消耗少量Gemini額度，不新增比較研究樣本。

## 官方來源

- Render Web Services：https://render.com/docs/web-services
- Docker：https://render.com/docs/docker
- Blueprint欄位：https://render.com/docs/blueprint-spec
- Free限制：https://render.com/docs/free

查閱日期：2026-12-18。
