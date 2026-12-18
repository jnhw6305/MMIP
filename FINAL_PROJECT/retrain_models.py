"""Run original training recipe in a separate output folder; preserve frozen weights."""
import argparse
from pathlib import Path
import sys

def main():
    root=Path(__file__).resolve().parent
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,default=root/'uci_credit_full.csv')
    p.add_argument('--output',type=Path,default=root/'reproduced/retrained_models');a=p.parse_args()
    target=a.output.resolve();frozen=root/'outputs/real_data'
    if target==frozen.resolve() or frozen.resolve() in target.parents:raise ValueError('Use a separate output folder; preserve saved model fingerprints')
    import train_improved as train
    train.OUT=target;sys.argv=['train_improved.py','--data',str(a.data)]
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=1):train.main()

if __name__=='__main__':main()
