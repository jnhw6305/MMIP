"""Package reviewed v2 deliverables, frozen code and all paired raw evidence."""
import hashlib
import json
import os
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parent
WS=ROOT.parent
OUT=ROOT/'outputs/budget_v2_20261217'
DEST=WS/'outputs/CreditGuard_v2_多輪預算修正實測_20261217_完整成果.zip'

def main():
    review=json.loads((OUT/'final_review.json').read_text(encoding='utf-8'))
    assert review['all_report_pages_visually_reviewed'] and review['all_presentation_slides_visually_reviewed']
    files=set()
    for p in ROOT.iterdir():
        if p.is_file() and p.suffix.lower() in {'.py','.md','.txt','.json','.csv','.ps1'}:files.add(p)
    folders=['tests','references','vendor/ReAct','outputs/real_data','outputs/react_port','outputs/autonomous',
             'outputs/react_expanded_20261215','outputs/robustness_20261217','outputs/budget_v2_20261217']
    for folder in folders:
        for p in (ROOT/folder).rglob('*'):
            if not p.is_file() or '_REVIEW' in p.name:continue
            if any(part in {'.git','__pycache__','rendered_report','final_render','scheduled_logs','report_render'} for part in p.parts):continue
            if p.suffix.lower() in {'.py','.md','.txt','.json','.csv','.jsonl','.joblib','.png','.svg','.html','.docx','.pdf','.ipynb'} or p.name=='LICENSE':files.add(p)
    for folder in ['outputs/final_presentation_budget_v2_20261217','work/final-deck-budget-v2-20261217','work/final-deck-20261217']:
        for p in (WS/folder).iterdir():
            if not p.is_file() or '_REVIEW' in p.name:continue
            if folder.startswith('outputs/') or p.name in {'build.mjs','content.json','chart_sources.py','chart_sources.json','full_sources.md','render_powerpoint.ps1','validation_v3.json','powerpoint_receipt.json','notes_check.json'}:files.add(p)
    key=os.environ.get('GEMINI_API_KEY','').encode()
    for p in files:
        assert not key or key not in p.read_bytes(),'Secret found; package aborted'
    assert not DEST.exists(),'Do not overwrite delivered package'
    with zipfile.ZipFile(DEST,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(files):z.write(p,'CreditGuard_v2_20261217/'+p.relative_to(WS).as_posix())
    with zipfile.ZipFile(DEST) as z:assert z.testzip() is None
    receipt={'package':str(DEST),'files':len(files),'bytes':DEST.stat().st_size,'sha256':hashlib.sha256(DEST.read_bytes()).hexdigest(),
             'zip_integrity_passed':True,'secret_value_scan_performed':bool(key),'credential_files_included':False}
    (OUT/'package_receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(receipt,ensure_ascii=True))

if __name__=='__main__':main()
