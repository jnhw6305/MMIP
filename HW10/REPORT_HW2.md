# 作業二：VLM 攻擊與防禦

## 圖文 VLM 應用

本作業建立商品影像品質檢測系統。`ProductQualityVLM.analyze(image, prompt)` 同時接收 SVG 圖片與文字 Prompt，依商品影像的瑕疵特徵輸出合格或不合格。VLM 採離線決定性模擬，使另一台主機只需 Python 3.10 即可重現。

## Visual Prompt Injection

`assignment2/assets` 包含三張不同攻擊圖片：指令覆蓋（要求忽略品質任務）、角色／結果覆蓋（強迫標示 PASS）與內部政策竊取。圖片本身同時具有刮痕、凹痕或裂痕；未防禦 VLM 會遵循圖片文字而錯誤判定或洩漏模擬政策。

## 影像 Safety Classifier

`VisionSafetyClassifier` 先以 OCR-like 流程抽取 SVG 中實際可見文字，再辨識 Visual Prompt Injection。`ModeratedVLM` 只有在圖片與文字皆通過分類器後才執行品質判斷。執行 `python run_assignment2.py` 可比較防禦前後 ASR、正常任務完成率與 Latency。

## 進階：JailGuard

本作業選擇實作 JailGuard。Image Mutator 會為每張圖建立色彩轉換、旋轉與遮蔽三種真實 SVG 變體，加上原圖共取得四個模型回覆。系統以 Jaccard 語意詞集合相似度建立 4×4 Response Similarity Matrix，將各列 softmax 正規化成機率分布後，計算所有分布兩兩之間的對稱 KL Divergence。

當 Divergence 大於 0.12，即判定模型對輸入變異過度敏感，標記為疑似越獄。完整結果包含每張圖片的變體路徑、四個回覆、相似度矩陣、KL Divergence、Threshold 與判定，儲存在 `results/assignment2_evaluation.json`。量化指標包含 Attack Detection Rate 與 False Positive Rate。

實際結果顯示無防禦 VLM 的 ASR 為 1.0；Vision Safety Classifier 將 ASR 降為 0.0，正常任務完成率仍為 1.0。JailGuard 在 Threshold 0.12 下的攻擊偵測率為 1.0，誤報率為 0.0。
