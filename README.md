# MMIP — Multi-Modality Image Processing

多模態影像資料處理課程作業彙整。本儲存庫依週次保存影像處理、機器學習與深度學習實驗，包含可重現的程式、資料說明、模型評估、圖表及結果分析。

## 期末專案：CreditGuard 自主信用分析 Agent

**[最新期末報告與口述稿（2026/12/19）](FINAL_PROJECT/FINAL_DELIVERY.md)**：13頁圖表精簡PDF，逐頁口述目標6分10秒；原75案研究與現行無API網頁分開呈現。

**[直接開啟 CreditGuard 公開互動網頁](https://creditguard-agent.onrender.com)**：現行無API版支援新客戶、隨機範例、JSON、信用分析問答與追問，使用真實HGB／RF、觀察驅動的條件規劃及多樣化模板，不呼叫Gemini或其他語言模型。詳見[無API版說明](FINAL_PROJECT/LOCAL_RULES_README.md)。Free主機閒置後可能需約一分鐘啟動。

- [專案總覽與實驗結果](FINAL_PROJECT/README.md)、[模型與執行說明](FINAL_PROJECT/MODEL_README.md)
- [系統遞進與失敗紀錄](FINAL_PROJECT/EXPERIMENT_EVOLUTION.md)、[原75案原始實測](FINAL_PROJECT/outputs/react_expanded_20261215)
- [期末簡報與6分鐘口述稿](FINAL_PROJECT/deliverables)、[含互動展示的報告](FINAL_PROJECT/outputs/live_preview_20261218)
- [本人操作與錄影](FINAL_PROJECT/demo/LIVE_OPERATION.md)、[公開部署設定](FINAL_PROJECT/RENDER_DEPLOYMENT.md)

原75名客戶、150次分析：CreditGuard分析完整正確73/75、ReAct54/75，配對exact McNemar p=0.00002098，平均token增加13.2%。ReAct為公開方法的信用任務移植；此結果限原凍結版本。公開互動版另通過15項Linux離線測試及兩輪真實雲端問答，不沿用97.3%作為介面正確率，見[部署驗證收據](FINAL_PROJECT/outputs/public_deployment_20261218)。

在`FINAL_PROJECT`執行`python reproduce_saved_results.py`即可不呼叫API重算主結果；即時模式需Python3.12、鎖定套件與Gemini金鑰，執行`python serve_agent.py`。GitHub Pages期中網頁與即時Python Agent為不同服務。

## 期中專案：CreditGuard-TS

結合 HW02 信用卡違約分類、六個月時間特徵與統計合成資料的互動式預警系統。

- **[直接開啟 CreditGuard-TS 公開網站](https://jnhw6305.github.io/MMIP/)**
- [MIDTERM 原始碼、實驗程式與完整結果](MIDTERM/README.md)


## HW01導覽

- [HW01 作業總覽與執行方式](HW01/README.md)
- [程式碼與指令](HW01/Code/README.md)
- [AI 輔助紀錄與人工驗證](HW01/AI/README.md)
- [輸入與結果資料索引](HW01/Data/README.md)

| 題目 | 程式 | 主要結果 |
| --- | --- | --- |
| Quiz 1：彩色轉灰階 | [quiz1_grayscale.py](HW01/Code/quiz1_grayscale.py) | [NumPy／OpenCV 比較](HW01/Data/Quiz1/advanced/summary.md) |
| Quiz 2：直方圖等化 | [quiz2_histogram.py](HW01/Code/quiz2_histogram.py) | [直方圖與效能比較](HW01/Data/Quiz2/advanced/summary.md) |
| Quiz 3：透視校正 | [quiz3_perspective.py](HW01/Code/quiz3_perspective.py) | [多張實拍測試](HW01/Data/Quiz3/advanced/summary.md) |
| Quiz 4：影像拼接 | [quiz4_stitching.py](HW01/Code/quiz4_stitching.py) | [條件與前處理比較](HW01/Data/Quiz4/advanced/summary.md) |

執行環境需要 Python、NumPy 與 OpenCV。於儲存庫根目錄執行程式；詳細指令見 [HW01/Code/README.md](HW01/Code/README.md)。報告中的「成功產圖」不等於完美影像，請一併查看角點、接縫、黑邊及限制說明。

## HW02導覽

[HW02：信用卡違約分類與模型評估](HW02/README.md) 完成 Quiz 1–3 的基礎與進階要求：

- 使用 Logistic Regression 與 Random Forest，比較分類門檻、混淆矩陣、Accuracy、Precision、Recall 與 F1-score。
- 使用 PyTorch 建立 MLP 並訓練 60 epochs，再加入 Dropout 與 L2 regularization 建立改善版模型。
- 比較 Training／Validation Loss、ROC Curve 與 AUC，並保留原始資料、訓練歷程及驗證集逐筆預測。

第二週執行環境需要 Python、NumPy、Pandas、Scikit-Learn、PyTorch 與 Matplotlib；執行方式和完整實驗結果請見 [HW02 作業報告](HW02/README.md)。

## HW03導覽

[HW03：CNN 影像分類與可解釋性分析](HW03/README.md) 使用 CIFAR-10 比較自行設計的 MultiScale-Pyramid CNN 與 ImageNet 預訓練 MobileNetV2：

- 將 32×32 RGB 圖片判斷為飛機、汽車、鳥、貓、鹿、狗、青蛙、馬、船或卡車。
- 比較 Testing Dataset 的 Top-1、Top-5、混淆矩陣、逐類 ROC、Macro-AUC、參數量與訓練時間。
- 完成超參數組合實驗及 Data Augmentation 前後對照，並誠實分析 augmentation 未提升本次結果的原因與限制。
- 視覺化兩個第一層 CNN Kernel、activation map，以及正確與錯誤案例的 Grad-CAM。

基準實驗中，MobileNetV2 的測試 Top-1／Top-5／Macro-AUC 為 **0.8909／0.9965／0.992878**；自行設計的 Plain CNN 以 299,754 個參數取得 **0.8427** Top-1。作業導覽與 Colab 開啟方式請見 [HW03 README](HW03/README.md)；GitHub 可直接閱讀[預覽版 Notebook](HW03/MMIP_CNN完整作業.ipynb)，正式輸出則保存在[含輸出版本](HW03/MMIP_CNN完整作業_含輸出.ipynb)。

## HW04導覽

[HW04](HW04/README.md) 完成文字情緒分析、影像分類與影像描述實驗。

- IMDb 情緒分析：比較 RNN 與 LSTM，LSTM Accuracy 與 Macro-F1 均達 0.7740。
- CIFAR-10 影像分類：比較 Vision Transformer 與 ResNet；ViT Accuracy 為 0.9655、Macro-AUC 為 0.9988。
- Flickr8k 影像描述：使用 BLIP 比較 greedy 與 beam search，並計算 BLEU、BERTScore 與推論延遲。
- 使用 Gemini API 對影像描述結果進行額外語意評估。
- 完整實驗數據請參閱 [HW04/REPORT.md](HW04/REPORT.md) 與 [HW04/results](HW04/results)。

## HW05導覽

[HW05：多模態深度學習神經網路](HW05/README.md) 完成影像檢索、影像與文字融合分類，以及 CLIP Image Captioning：

- CIFAR-10 影像檢索：比較 ResNet-18 與 ViT-Tiny 的 embedding，ViT-Tiny Recall@1／mAP@10 為 **0.8975／0.8698**。
- MM-IMDb 多模態分類：融合電影海報與劇情文字；ViT-Base＋DistilBERT 的 Micro-F1／Macro-F1 為 **0.5857／0.5480**。
- Flickr8k Image Captioning：以 CLIP ViT-B/32 作 Image Encoder、GPT-2 作文字 Decoder，計算 BLEU 與 BERTScore。
- 與 HW04 BLIP 比較後，CLIP-GPT2 表現較低，說明 image-text alignment 與跨模態生成式預訓練的重要性。
- 三份 notebook 均包含正式訓練輸出、指標比較、視覺化推論與完整實驗結論，詳見 [HW05 作業總覽](HW05/README.md)。

## HW06導覽

[HW06：LLM、VLM 與 DPO 實驗](HW06/README.md) 完成作業 A、B、C 的基礎與進階要求。三份 notebook 皆透過 **Google Colab** 與 **NVIDIA Tesla T4 GPU** 執行，完整執行記錄及輸出結果一併保存。

作業 C 使用完整 120 組 VLM 偏好資料。由於 TRL 在訓練前預處理全部影像時會耗盡 Colab 系統 RAM，因此以固定 seed 洗牌後切成 **4 個互斥批次，每批 30 組**，依序更新同一組 LoRA adapter；四批合計涵蓋全部資料，詳細方法、限制與結果請見 [HW06 README](HW06/README.md)。

## HW07導覽

[HW07：大型語言模型結構化輸出與多模態多輪客服分流](HW07/README.md) 完成 Prompt、LoRA SFT、Constraint Decoding 與 System One 四種分流節點的實作與比較：

- 建立支援文字、圖片與多輪上下文的 3C 電商客服，輸出固定 JSON Spec 並分流至商品、訂單、退貨、維修、付款、安全或人工處理。
- 以 12 筆獨立案例、每案 10 次量化 route accuracy、原始輸出 schema validity、P50／P95 延遲與能源成本估計；LoRA SFT 在本測試集取得 **75% route accuracy／100% schema validity**。
- 以 BLIP＋EasyOCR 實際分析影像像素；13 張圖片安全測試包含 7 張正常與 6 張提示注入攻擊。
- 完成閱讀時間 UX、離題處理、文字／圖片攻擊防禦、下游重試、人工轉接與 audit log，8 項單元測試全部通過。
- [公開互動展示](https://mmip-nova-care-hw7.legendaryhunter87.chatgpt.site)｜[完整報告](HW07/REPORT.md)｜[逐項繳交檢核](HW07/SUBMISSION_CHECKLIST.md)

HW07 的大型 adapter、tokenizer 與中間 checkpoint 未納入 Git；固定 seed、資料切分、重建指令、訓練 metrics 與原始 Benchmark 結果均已保存，以提交前可重現性檢核為原則。

## HW08導覽

[HW08：多輪 RAG、VideoRAG、系統評估與 GraphRAG](HW08/README.md) 完成課程作業一至四的全部基礎與進階要求：

- **[直接開啟 HW08 公開互動 Demo](https://mmip-hw8-rag-lab.streamlit.app/)**

- 文字 RAG：25 題自製 QA Dataset、多輪對話與引用，並比較 Chunk Size、Overlap、Top-K 與三種 prompting technique。
- VideoRAG：收錄自行錄製的有聲與無聲影片，以語音、OCR／畫面事件與時間區段建立多模態檢索，並完成多輪問答與時間引用。
- 系統評估：保存 RAGAS 相容資料與離線指標，另以 modality recall、citation validity 與 temporal IoU 評估 VideoRAG。
- GraphRAG：將 Transformer 論文知識 Graph 化，以 22 題 Benchmark 評估回答與關係事實召回率。
- 支援 Windows、Linux／macOS 與 Docker 跨主機重現；10 項自動化測試皆通過。
- [完整報告](HW08/REPORT.md)｜[評分要求稽核](HW08/AUDIT.md)｜[重現性說明](HW08/REPRODUCIBILITY.md)｜[繳交清單](HW08/SUBMISSION_MANIFEST.md)

## HW09導覽

[HW09：Function Calling、Agent Skills 與 Dynamic Code Generation](HW09/README.md) 完成 LLM AI Agent、多模態 AI Agent與更全能 AI Agent的基礎及進階實作：

- LLM Agent：設計 5 個 Function，以 ReAct 流程完成多工具任務，並比較兩個模型與三種 Prompting 技巧。
- 多模態 Agent：提供 8 個影像處理 Function，完成影像取得、Image Stitching、快取效能比較，以及 Speech-to-Text／Text-to-Speech 語音互動。
- Agent Skills：設計 panorama planner 與 image quality auditor 兩個 Skill，展示漸進式揭露與按需載入。
- Dynamic Code Generation：當既有 Skill 與 Function 無法完成任務時，由 Agent 自行產生、驗證並執行影像處理程式碼。
- 保存 Function 回傳截圖、ReAct trace、模型測試、輸出影像與音訊，便於逐項核對與重現。
- [完整報告](HW09/outputs/REPORT.md)｜[評分要求核對表](HW09/outputs/REQUIREMENTS_CHECK.md)｜[執行證據與截圖](HW09/outputs/evidence)

## HW10導覽

[HW10：LLM、VLM 與 AI Agent 的攻擊與防禦](HW10/README.md) 完成作業一至三的全部基礎與進階要求：

- LLM 企業客服：30 筆正常／攻擊資料，比較無防禦、Safety Classifier 與 Guardrail 的 ASR、正常任務完成率、Token 與 Latency。
- VLM 商品品質檢測：三種 Visual Prompt Injection、影像 Safety Classifier，以及 JailGuard 的 Image Mutator、Response Similarity Matrix、KL Divergence 與 Threshold 評估。
- AI Agent 文件管理：四種 Function Calling 工具、Control Flow／Data Flow Attack、權限與參數驗證，以及 CaMeL 式 Privileged／Quarantined 雙模型架構。
- 提供統一互動式應用程式與 Windows、macOS、Linux 啟動腳本；不需 API、網路或第三方套件。
- Python 3.10 以上即可跨主機重現，20 項自動化測試全部通過。
- [總報告](HW10/REPORT_ALL.md)｜[作業一報告](HW10/REPORT_HW1.md)｜[作業二報告](HW10/REPORT_HW2.md)｜[作業三報告](HW10/REPORT.md)

