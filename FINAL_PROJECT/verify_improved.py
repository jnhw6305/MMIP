"""Validate saved-model reproducibility and exported split integrity."""
import json
import subprocess
import sys
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
from train_improved import predict_bundle

root=Path(__file__).resolve().parent
out=root/'outputs/real_data'
manifest=pd.read_csv(out/'split_manifest.csv')
assert len(manifest)==30000 and manifest.ID.is_unique
assert manifest.split.value_counts().to_dict()=={'train':19200,'test':6000,'selection':2400,'threshold':2400}
raw=pd.read_csv(root/'uci_credit_full.csv')
b=joblib.load(out/'creditguard_selected.joblib')
features=b['features']
raw=raw.rename(columns={f'X{i+1}':n for i,n in enumerate(features)})
pred=pd.read_csv(out/'test_predictions.csv')
x=raw.set_index('ID').loc[pred.ID,features]
with threadpool_limits(limits=1):
    actual=predict_bundle(b,x)
assert np.allclose(actual,pred[b['name']],atol=1e-12)
example=x.iloc[0].to_dict()
(out/'example_customer.json').write_text(json.dumps(example,indent=2),encoding='utf-8')
p=subprocess.run([sys.executable,str(root/'predict_improved.py')],input=json.dumps(example),text=True,capture_output=True,check=True)
answer=json.loads(p.stdout)
assert abs(answer['probability']-actual[0])<1e-12
print('PASS: 30000 unique IDs, disjoint splits, saved-model test predictions, JSON tool inference')
print(p.stdout)
