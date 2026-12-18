# 參考資料與實測來源

## [1] Yeh（2016）UCI信用卡資料集

Yeh, I.-C. (2016). *Default of Credit Card Clients* [Dataset]. UCI Machine Learning Repository. 30,000筆、23個解釋變數。

https://doi.org/10.24432/C55S3H

## [2] Yao等（2023）ReAct，ICLR

Yao, S., Zhao, J., Yu, D., Du, N., Shafran, I., Narasimhan, K., & Cao, Y. (2023). *ReAct: Synergizing Reasoning and Acting in Language Models*. ICLR.

https://arxiv.org/abs/2210.03629

## [3] ReAct作者程式，固定commit 6bdb3a1

ysymyth/ReAct，`hotpotqa.ipynb`。固定完整commit：`6bdb3a1fd38b8188fc7ba4102969fe483df8fdc9`。本研究移植其逐步工具迴圈，並改用Gemini及信用分析工具，未宣稱重現原論文的模型、資料與分數。

https://github.com/ysymyth/ReAct/blob/6bdb3a1fd38b8188fc7ba4102969fe483df8fdc9/hotpotqa.ipynb

## [4] Lundberg與Lee（2017）SHAP

Lundberg, S. M., & Lee, S.-I. (2017). *A Unified Approach to Interpreting Model Predictions*. Advances in Neural Information Processing Systems, 30.

https://arxiv.org/abs/1705.07874

## [5] Ribeiro等（2016）LIME

Ribeiro, M. T., Singh, S., & Guestrin, C. (2016). *“Why Should I Trust You?”: Explaining the Predictions of Any Classifier*. KDD.

https://arxiv.org/abs/1602.04938

## [6] Wachter等（2018）反事實解釋

Wachter, S., Mittelstadt, B., & Russell, C. (2018). *Counterfactual Explanations without Opening the Black Box: Automated Decisions and the GDPR*. Harvard Journal of Law & Technology. arXiv初版為2017，修訂版及期刊參考年份為2018。

https://arxiv.org/abs/1711.00399

## [7] Greshake等（2023）間接Prompt Injection

Greshake, K., Abdelnabi, S., Mishra, S., Endres, C., Holz, T., & Fritz, M. (2023). *Not what you've signed up for: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection*.

https://arxiv.org/abs/2302.12173

## [8] Statsmodels，exact McNemar文件

Statsmodels Developers. *statsmodels.stats.contingency_tables.mcnemar*. 查閱日期：2026/12/16。exact=True使用二項分布。

https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html

## [9] SciPy，binomtest與bootstrap文件

SciPy Developers. *scipy.stats.binomtest*、*scipy.stats.bootstrap*. 查閱日期：2026/12/16。

本研究以二項檢定計算雙尾exact McNemar，並用自寫的分層配對百分位bootstrap重抽20,000次，固定seed=20261216。bootstrap文件作為方法參考，實作並未直接採用SciPy預設的BCa區間。

https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binomtest.html

https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html

## [10] 本研究，2026/12/15–16配對實測

陳浚豪。*CreditGuard與ReAct信用風險自主分析配對實測* [未出版課程研究資料]。75名新客戶、150次分析。Gold由公開數值政策與工具產生，與真實違約標籤及獨立專家判斷分開。

FINAL_PROJECT/outputs/react_expanded_20261215/，summary.csv、paired_statistics.json、runs/、audit.json

## 實測來源對照

|簡報頁次|檔案／證據|
|---|---|
|2|outputs/real_data/model_comparison.csv，6000筆分類測試|
|3–5|react_credit.py、preregistration.json及X046／X024／X036 trace|
|6|sensitivity_summary.json、sensitivity_evidence.csv、X043 trace|
|7|summary.csv、paired_statistics.json，75配對與72完成配對|
|8|scenario_breakdown.csv、failure_analysis.csv|
|9|summary.csv，API usage與工具／計時紀錄|
|10|human_review_queue.csv、三注入模板與逐案結果|
|11|audit.json、verification_events.csv及原react_port先導|

上述擴大實測檔案均位於FINAL_PROJECT/outputs/react_expanded_20261215/。原始15案位於FINAL_PROJECT/outputs/react_port/，不併入擴大主檢定。

完整程式、模型與原始紀錄已另包裝為 `outputs/CreditGuard_Expanded_75cases_20261216.zip`。簡報附件包僅包含PPTX、PDF、口述稿、優勢答辯與本來源表。

參考版式：2026/12/5的「陳浚豪-信用卡違約風險預測.pdf」，沿用綠白配色與學術報告層級，重建為可編輯的成果簡報。原檔保留。


## [11] 四類問題覆蓋探索性補測

[11] 本研究探索性補測：FINAL_PROJECT/outputs/robustness_20261217/preregistration.json、family_summary.csv、question_scores.csv、episode_scores.csv、turn_scores.csv、answer_diagnostics.csv、audit.json及36份runs。12名獨立客戶、18配對任務，每組120題。原嚴格評分保留，補充內容／引用拆解為描述性診斷。

逐題嚴格完成率及遺漏率的分母為題目；成本為任務／整段對話。每類只有3名獨立客戶，不作新顯著性主張。
