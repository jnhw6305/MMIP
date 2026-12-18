"""Real-data benchmark. Select on development data, evaluate once on test.
Run: python train_improved.py --data ../MMIP-source/HW02/UCI_Credit_Card.csv
"""
import argparse
import hashlib
import json
import platform
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss,
                             confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'outputs' / 'real_data'
PAY = ['PAY_0','PAY_2','PAY_3','PAY_4','PAY_5','PAY_6']


def engineer(x):
    """Row-only domain features: no fitting or target access."""
    z = x.copy()
    bill = x[[f'BILL_AMT{i}' for i in range(1,7)]].to_numpy()
    paid = x[[f'PAY_AMT{i}' for i in range(1,7)]].to_numpy()
    delay = x[PAY].to_numpy()
    limit = np.maximum(x.LIMIT_BAL.to_numpy(), 1)
    z['delay_count'] = (delay > 0).sum(axis=1)
    z['delay_max'] = delay.max(axis=1)
    z['delay_recent_change'] = delay[:,0] - delay[:,1]
    z['delay_mean'] = delay.mean(axis=1)
    z['bill_trend'] = bill[:,0] - bill[:,-1]
    z['bill_volatility'] = bill.std(axis=1)
    z['mean_utilization'] = bill.mean(axis=1) / limit
    z['recent_utilization'] = bill[:,0] / limit
    z['payment_coverage'] = np.clip(paid.sum(axis=1) / np.maximum(abs(bill).sum(axis=1),1000), 0,10)
    z['recent_coverage'] = np.clip(paid[:,0] / np.maximum(abs(bill[:,0]),1000),0,10)
    z['zero_payment_count'] = (paid == 0).sum(axis=1)
    return z


def threshold_for(y, p, metric):
    ts = np.linspace(.05,.8,151)
    scorer = f1_score if metric == 'f1' else accuracy_score
    return float(max(ts, key=lambda t: scorer(y,p >= t)))


def metrics(y,p,t):
    pred = p >= t
    tn,fp,fn,tp = confusion_matrix(y,pred).ravel()
    return dict(threshold=t, accuracy=accuracy_score(y,pred), precision=precision_score(y,pred,zero_division=0),
                recall=recall_score(y,pred), f1=f1_score(y,pred), roc_auc=roc_auc_score(y,p),
                pr_auc=average_precision_score(y,p), brier=brier_score_loss(y,p),
                tn=int(tn),fp=int(fp),fn=int(fn),tp=int(tp))


def predict_bundle(bundle, x):
    data = engineer(x) if bundle['engineered'] else x
    p = bundle['model'].predict_proba(data)[:,1]
    return p


def paired_bootstrap(y, base, proposed, n=300):
    rng = np.random.default_rng(2026)
    differences=[]
    for _ in range(n):
        idx=rng.integers(0,len(y),len(y))
        differences.append(roc_auc_score(y[idx],proposed[idx])-roc_auc_score(y[idx],base[idx]))
    return dict(metric='AUC difference: selected engineered minus RF', replicates=n,
                lower_95=float(np.quantile(differences,.025)),upper_95=float(np.quantile(differences,.975)))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--data',type=Path,default=ROOT/'uci_credit_full.csv')
    args=parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    raw=pd.read_csv(args.data)
    if 'Y' in raw.columns:
        names=['LIMIT_BAL','SEX','EDUCATION','MARRIAGE','AGE']+PAY+[f'BILL_AMT{i}' for i in range(1,7)]+[f'PAY_AMT{i}' for i in range(1,7)]
        raw=raw.rename(columns={**{f'X{i+1}':n for i,n in enumerate(names)},'Y':'default.payment.next.month'})
    if len(raw)!=30000 or raw.isna().any().any():
        raise ValueError('Expected complete 30,000-row UCI dataset without missing values')
    y=raw['default.payment.next.month'].to_numpy()
    x=raw.drop(columns=['ID','default.payment.next.month'])
    # Same 19,200/4,800/6,000 split as midterm; calibration partition is
    # subdivided to separate hyperparameter selection and threshold selection.
    dev, test=train_test_split(np.arange(len(y)),test_size=.2,stratify=y,random_state=42)
    train,cal=train_test_split(dev,test_size=.2,stratify=y[dev],random_state=42)
    select,tune=train_test_split(cal,test_size=.5,stratify=y[cal],random_state=43)
    split=np.full(len(y),'train',dtype=object)
    split[test]='test';split[select]='selection';split[tune]='threshold'
    pd.DataFrame({'ID':raw.ID,'split':split}).to_csv(OUT/'split_manifest.csv',index=False)
    configs=[('LR',False,LogisticRegression(max_iter=2000)),
             ('RF_midterm',False,RandomForestClassifier(n_estimators=260,min_samples_leaf=4,max_features='sqrt',class_weight='balanced_subsample',random_state=42,n_jobs=1))]
    for eng in (False,True):
        for leaves in (7,15,31):
            configs.append((f'HGB_{"domain" if eng else "raw"}_{leaves}',eng,
                            HistGradientBoostingClassifier(max_iter=180,max_leaf_nodes=leaves,learning_rate=.06,l2_regularization=5,early_stopping=False,random_state=42)))
    bundles={}; selection=[]
    for name,eng,model in configs:
        if name=='LR': model=make_pipeline(StandardScaler(),model)
        started=time.perf_counter()
        model.fit(engineer(x.iloc[train]) if eng else x.iloc[train],y[train])
        bundle=dict(model=model,engineered=eng,features=list(x.columns),train_seconds=time.perf_counter()-started)
        p=predict_bundle(bundle,x.iloc[select])
        selection.append(dict(model=name,selection_auc=roc_auc_score(y[select],p),selection_pr_auc=average_precision_score(y[select],p)))
        bundles[name]=bundle
        print(name,selection[-1],flush=True)
    scores=pd.DataFrame(selection).set_index('model')
    raw_best=max((n for n in bundles if n.startswith('HGB_raw')),key=lambda n:scores.loc[n,'selection_auc'])
    domain_best=max((n for n in bundles if n.startswith('HGB_domain')),key=lambda n:scores.loc[n,'selection_auc'])
    selected=['LR','RF_midterm',raw_best,domain_best]
    # These identities are frozen before inspecting any test labels.
    scores.to_csv(OUT/'selection_results.csv')
    records=[];predictions=pd.DataFrame({'ID':raw.ID.iloc[test].to_numpy(),'label':y[test]})
    test_prob={}
    for name in selected:
        b=bundles[name]
        pcal=predict_bundle(b,x.iloc[tune])
        b['thresholds']={policy:threshold_for(y[tune],pcal,policy) for policy in ('f1','accuracy')}
        p=predict_bundle(b,x.iloc[test]);test_prob[name]=p
        predictions[name]=p
        # Warmup, then repeated end-to-end predictions including feature engineering.
        predict_bundle(b,x.iloc[test])
        batch=[];single=[]
        for _ in range(9):
            start=time.perf_counter();predict_bundle(b,x.iloc[test]);batch.append((time.perf_counter()-start)*1000)
            start=time.perf_counter();predict_bundle(b,x.iloc[test[:1]]);single.append((time.perf_counter()-start)*1000)
        b['name']=name
        joblib.dump(b,OUT/f'{name}.joblib')
        for policy,t in b['thresholds'].items():
            row=dict(model=name,policy=policy,**metrics(y[test],p,t),
                     batch_6000_ms=float(np.median(batch)),single_ms=float(np.median(single)),
                     train_seconds=b['train_seconds'],file_bytes=(OUT/f'{name}.joblib').stat().st_size)
            records.append(row)
    results=pd.DataFrame(records);results.to_csv(OUT/'model_comparison.csv',index=False)
    predictions.to_csv(OUT/'test_predictions.csv',index=False)
    chosen=bundles[domain_best]
    joblib.dump(chosen,OUT/'creditguard_selected.joblib')
    ci=paired_bootstrap(y[test],test_prob['RF_midterm'],test_prob[domain_best])
    metadata=dict(dataset_sha256=hashlib.sha256(args.data.read_bytes()).hexdigest(),
                  python=platform.python_version(),sklearn=sklearn.__version__,numpy=np.__version__,
                  threads=1,selected_domain=domain_best,selected_raw=raw_best,
                  selection_metric='ROC AUC on selection partition only',bootstrap=ci,
                  split_counts=pd.Series(split).value_counts().to_dict())
    (OUT/'experiment_metadata.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
    # Standalone SVG; axes are labeled and every selected model is shown.
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="400"><rect width="960" height="400" fill="white"/><text x="30" y="35" font-size="22">Held-out model comparison (F1 threshold policy)</text>']
    for i,row in enumerate(results[results.policy=='f1'].to_dict('records')):
        yy=80+i*70
        svg.append(f'<text x="20" y="{yy}" font-size="16">{row["model"]}</text><rect x="230" y="{yy-18}" width="{row["roc_auc"]*600}" height="23" fill="#159a9c"/><text x="750" y="{yy}" font-size="15">AUC {row["roc_auc"]:.4f}</text>')
    svg.append('<text x="30" y="385" font-size="13">Bar length: ROC AUC (0 to 1). Same held-out 6,000 customers.</text></svg>')
    (OUT/'auc_comparison.svg').write_text(''.join(svg),encoding='utf-8')
    lines=['# 真實資料模型改善結果','', '所有模型使用相同獨立測試集。模型參數以 selection 集選擇，門檻以 threshold 集選擇。','',
           '|模型|門檻策略|Accuracy|Recall|F1|AUC|PR AUC|6000筆毫秒|單筆毫秒|','|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for r in records:
        lines.append(f'|{r["model"]}|{r["policy"]}|{r["accuracy"]:.4f}|{r["recall"]:.4f}|{r["f1"]:.4f}|{r["roc_auc"]:.4f}|{r["pr_auc"]:.4f}|{r["batch_6000_ms"]:.2f}|{r["single_ms"]:.2f}|')
    lines+=['',f'選出的領域特徵模型：{domain_best}。',f'對 RF 的配對 AUC 差異 95% bootstrap CI：[{ci["lower_95"]:.4f}, {ci["upper_95"]:.4f}]（300次）。',
            '', '## 個人設計與可宣稱範圍','',
            '- 自製部分：11個信用行為特徵、分離模型選擇與門檻選擇的流程、品質與速度量測、可供 Agent 使用的部署接口。',
            '- 分類演算法使用既有 LR / RF / HistGradientBoosting，不能宣稱為自行發明的演算法。',
            '- raw HGB 對 domain HGB 是特徵工程消融；若 domain 沒有勝出，需如實回報。',
            '- F1與Accuracy門檻策略的目標不同，禁止跨策略挑分比較。',
            '- 時間包含特徵處理，同一程序單執行緒、暖機後9次中位數；不含磁碟載入、網路或LLM。',
            '- 已知期中曾使用此固定測試切分；本次不以測試集調參，但不能視為全新外部驗證。',
            '- 本結果衡量底層預測器，不能當作LLM Agent自主性或端到端速度的證據。',
            '', '來源：https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingClassifier.html',
            '方法：https://scikit-learn.org/stable/common_pitfalls.html']
    (OUT/'RESULTS.md').write_text('\n'.join(lines),encoding='utf-8')
    print(results.to_string(index=False),flush=True)


if __name__=='__main__':
    with threadpool_limits(limits=1):
        main()
