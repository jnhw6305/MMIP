"""Package reviewed v3/v3.1 evidence, prior baselines and authoring inputs."""
import hashlib
import json
import os
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parent;WS=ROOT.parent;OUT=ROOT/'outputs/answer_v3_20261217'
DEST=WS/'outputs/CreditGuard_v3_逐題證據編譯與新案例實測_20261217.zip'

def main():
    review=json.loads((OUT/'final_review.json').read_text(encoding='utf-8'))
    assert review['all_report_pages_visually_reviewed'] and review['all_presentation_slides_visually_reviewed']
    files=set()
    for f in ROOT.iterdir():
        if f.is_file() and f.suffix.lower() in {'.py','.md','.txt','.json','.csv','.ps1'}:files.add(f)
    for folder in ['tests','references','vendor/ReAct','outputs/real_data','outputs/autonomous','outputs/react_port','outputs/react_expanded_20261215','outputs/robustness_20261217','outputs/budget_v2_20261217','outputs/answer_v3_20261217','outputs/answer_v3_compact_20261217']:
        for f in (ROOT/folder).rglob('*'):
            if not f.is_file() or '_REVIEW' in f.name:continue
            if any(v in {'.git','__pycache__','rendered_report','final_render','scheduled_logs','report_render'} for v in f.parts):continue
            if f.suffix.lower() in {'.py','.md','.txt','.json','.csv','.jsonl','.joblib','.png','.svg','.html','.docx','.pdf','.ipynb'} or f.name=='LICENSE':files.add(f)
    for folder in ['outputs/final_presentation_answer_v3_20261217','work/final-deck-answer-v3-20261217','work/final-deck-budget-v2-20261217','work/final-deck-20261217']:
        for f in (WS/folder).iterdir():
            if f.is_file() and '_REVIEW' not in f.name and (folder.startswith('outputs/') or f.name in {'build.mjs','content.json','chart_sources.py','chart_sources.json','full_sources.md','render_powerpoint.ps1','validation_v3_answer.json','validation_v3_answer2.json','powerpoint_receipt.json','notes_check.json'}):files.add(f)
    key=os.environ.get('GEMINI_API_KEY','').encode()
    for f in files:assert not key or key not in f.read_bytes(),'Secret found; archive aborted'
    assert not DEST.exists(),'Refusing to overwrite delivered archive'
    with zipfile.ZipFile(DEST,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for f in sorted(files):z.write(f,'CreditGuard_AnswerV3_20261217/'+f.relative_to(WS).as_posix())
    with zipfile.ZipFile(DEST) as z:assert z.testzip() is None
    receipt={'path':str(DEST),'files':len(files),'bytes':DEST.stat().st_size,'sha256':hashlib.sha256(DEST.read_bytes()).hexdigest(),'zip_integrity_passed':True,'secret_scan_performed':bool(key),'credential_files_included':False}
    (OUT/'package_receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(receipt,ensure_ascii=True))

if __name__=='__main__':main()
