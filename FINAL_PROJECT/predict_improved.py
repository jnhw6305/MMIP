"""JSON stdin -> JSON stdout interface for a future tool-calling Agent."""
import json
import sys
from pathlib import Path
import joblib
import pandas as pd
from train_improved import predict_bundle

root=Path(__file__).resolve().parent
bundle=joblib.load(root/'outputs/real_data/creditguard_selected.joblib')
request=json.load(sys.stdin)
missing=set(bundle['features'])-set(request)
if missing:
    raise ValueError(f'Missing input fields: {sorted(missing)}')
x=pd.DataFrame([{f:float(request[f]) for f in bundle['features']}])
p=float(predict_bundle(bundle,x)[0])
t=bundle['thresholds']['f1']
print(json.dumps(dict(model=bundle['name'],probability=p,threshold=t,prediction=int(p>=t))))
