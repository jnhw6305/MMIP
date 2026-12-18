"""Portable original75 Agent entry point. No gold labels, no benchmark reruns."""
import argparse
import json
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parent

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=ROOT/'outputs/real_data/example_customer.json')
    p.add_argument('--mode',choices=['fixed','creditguard','react'],default='fixed',help='fixed uses local numerical tools only; other modes call Gemini with your own key')
    p.add_argument('--output',type=Path,default=ROOT/'outputs/new_customer/result.json')
    a=p.parse_args()
    if a.mode!='fixed' and not os.environ.get('GEMINI_API_KEY'):p.error('Set GEMINI_API_KEY in your process environment to use Gemini; key is never written to source or output.')
    from autonomous_agent import ToolBox,run_case
    from react_credit import TextGemini,run_react
    value=json.loads(a.input.read_text(encoding='utf-8-sig'))
    case=value if 'record' in value else {'case_id':'LOCAL_CUSTOMER','record':value}
    case.setdefault('case_id','LOCAL_CUSTOMER')
    box=ToolBox()
    if a.mode=='fixed':result=run_case(box,case,'fixed')
    else:
        examples=(ROOT/'outputs/react_expanded_20261215/training_examples.txt').read_text(encoding='utf-8')
        result=run_react(box,case,a.mode,TextGemini(),examples)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'mode':a.mode,'api_calls':result.get('llm_calls',0),'final':result['final'],'error':result.get('error'),'output':str(a.output)},ensure_ascii=True))

if __name__=='__main__':main()
