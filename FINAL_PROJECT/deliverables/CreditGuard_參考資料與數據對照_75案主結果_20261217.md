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

## [11] 多問題補測

FINAL_PROJECT/outputs/robustness_20261217/，12名新客戶、36次執行；每組120題。不同問法重複不算獨立客戶，與75案分開。

## [12] v2多輪預算修正

FINAL_PROJECT/outputs/budget_v2_20261217/，3名回歸、6名新客戶，分開呈現。新客戶嚴格通過ReAct23/36、CG14/36，不能宣稱新版品質較好。

## [13] v3逐題證據編譯

FINAL_PROJECT/outputs/answer_v3_20261217/，12名新客戶、24次API分析，各84題；CG84/84，但7/12段token超額。同層控制為離線重播，非新增獨立Agent實驗。

## [14] v3.1精簡提示

FINAL_PROJECT/outputs/answer_v3_compact_20261217/，另6名新客戶、12次分析，各42題。ReAct28/42、CG42/42，兩組無漏答；客戶等權exact sign-flip p=0.0625，未達0.05；不能把42題當成42名獨立客戶。同編譯層ReAct離線控制42/42，不證明CG規劃較強。

## [15] v4延伸停止紀錄

FINAL_PROJECT/outputs/dependency_v4_20261217/status.json與runs/，96人方案已停止，僅一名客戶兩組完成。ReAct44015token、CG42246token均超40000，未作統計推論。本機9項測試是功能驗證，不能替代Agent實測。

## 簡報頁次與實測來源

|頁次|用途|證據|
|---|---|---|
|2|動機及預測器區別|UCI資料、SHAP/LIME/反事實文獻、outputs/real_data/model_comparison.csv|
|3|ReAct來源與工程差異|作者固定commit、REACT_REPRODUCTION.md、react_credit.py|
|4|75案公平設定|react_expanded_20261215/preregistration.json、frozen_manifest.json、schedule.json|
|5|自主工具軌跡|原75案runs/creditguard_X046.json、creditguard_X024.json、creditguard_X036.json|
|6|敏感性|原75案sensitivity_summary.json、sensitivity_evidence.csv、X043工具回傳|
|7|主要結果與配對檢定|原75案summary.csv、paired_statistics.json；原75案版本，非最新版本|
|8|六情境描述性拆解|原75案scenario_breakdown.csv、case_scores.csv；不另作多重顯著性宣稱|
|9|原75案成本|summary.csv與provider usage；非節流耗時不含整批跨日停等|
|10|新版限制|[12–15]各自獨立方案、逐題分數、usage、停止狀態|
|11|人工與安全範圍|原75案human_review_queue.csv、三模板15名注入客戶；無真實人工覆核及無防禦對照|
|12|貢獻與界線|原75案audit.json、verification_events.csv及新版補充|
|13|參考資料|公開來源[1–9]、原75案[10]及補充[11–15]|

## 主張範圍

原75案固定挑戰集、同Gemini／信用工具／預算下，完整分析成功54/75對73/75，差25.33個百分點，exact McNemar p=0.00002098；95%分層配對bootstrap區間17.33至33.33個百分點。CG平均token多13.2%，轉介正確率相同。指標包括程式驗證的作用，與違約預測Accuracy、純LLM推理及普遍Agent優劣分開。

本表編號對應簡報；Word報告保留原參考文獻編號，其[14]為作者程式、[15]為原75案、[16]為新版補充。

本次更新只重整保存的實測紀錄，沒有新增API請求、修改既有有效結果或重新啟動大規模實驗。
