"""Delayed local run, scoring and review-draft export. API key stays in memory."""
import argparse
import datetime
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parent
WS=ROOT.parent
OUT=ROOT/'outputs/budget_v2_20261217'
RUNTIME=Path('C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1215-218-0_26.1215.218.0_x64__3k8sg7r9htsxt/dependencies')
BUILD=WS/'work/final-deck-budget-v2-20261217'

def status(stage,**extra):
    data={'stage':stage,'updated':datetime.datetime.now().isoformat(),**extra}
    (OUT/'pipeline_status.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(data,ensure_ascii=True),flush=True)

def command(args,cwd=ROOT):
    subprocess.run([str(a) for a in args],cwd=cwd,check=True)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--not-before',required=True);args=parser.parse_args()
    deadline=datetime.datetime.fromisoformat(args.not_before)
    status('waiting_for_quota_reset',not_before=args.not_before)
    while datetime.datetime.now()<deadline:
        time.sleep(min(30,max(0,(deadline-datetime.datetime.now()).total_seconds())))
    status('running_frozen_pairs')
    command([sys.executable,'resume_budget_v2.py'])
    assert json.loads((OUT/'status.json').read_text(encoding='utf-8'))['status']=='complete'
    status('preparing_materials')
    command([RUNTIME/'python/python.exe','prepare_budget_v2_materials.py'])
    command([RUNTIME/'node/bin/node.exe',BUILD/'build.mjs'],cwd=WS)
    command(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',ROOT/'render_updated_report.ps1',
             '-InputPath',OUT/'CreditGuard_Final_Report_BudgetV2_20261217_REVIEW.docx',
             '-OutputPath',OUT/'CreditGuard_Final_Report_BudgetV2_20261217_REVIEW.pdf'])
    command(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',BUILD/'render_powerpoint.ps1'],cwd=WS)
    rendered=OUT/'report_render';rendered.mkdir(exist_ok=True)
    command([RUNTIME/'native/poppler/Library/bin/pdftoppm.exe','-scale-to','1400','-png',
             OUT/'CreditGuard_Final_Report_BudgetV2_20261217_REVIEW.pdf',rendered/'page'])
    sources=WS/'outputs/final_presentation_budget_v2_20261217/CreditGuard_參考資料與實測來源_20261217.md'
    prior=WS/'work/final-deck-20261217/full_sources.md'
    sources.write_text(prior.read_text(encoding='utf-8')+'\n\n## [12] 多輪預算修正\n\n'+(OUT/'REPORT_SECTION.md').read_text(encoding='utf-8'),encoding='utf-8')
    status('awaiting_visual_review',completed_executions=18,report_pages=len(list(rendered.glob('page-*.png'))),
           presentation_slides=13,requires_visual_review=True,
           note='Reopen this task to inspect every report page and slide before final delivery. REVIEW files are not yet visually approved.')

if __name__=='__main__':
    try:main()
    except Exception as exc:
        status('blocked',error=type(exc).__name__+': '+str(exc))
        raise
