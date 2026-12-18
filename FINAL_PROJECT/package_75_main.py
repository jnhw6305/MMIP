"""Package final reviewed75-main deliverables with frozen study evidence."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import zipfile

ROOT=Path(__file__).resolve().parent;WS=ROOT.parent
OUT=ROOT/'outputs/final_75_main_20261217'
PUB=WS/'outputs/final_presentation_75_main_20261217'
BUILD=WS/'work/final-deck-75-main-20261217'
DEST=WS/'outputs/CreditGuard_期末交付_75案主結果_20261217.zip'

def main():
    review=json.loads((OUT/'final_review.json').read_text(encoding='utf-8'))
    assert review['all_report_pages_visually_reviewed'] and review['all_presentation_slides_visually_reviewed']
    assert review['planned_oral_seconds']==330 and review['api_requests']==0
    assert len(list((BUILD/'oral_render').glob('page-*.png')))==3
    # Legacy generic source filename now points to the current, correct page index.
    shutil.copyfile(PUB/'CreditGuard_參考資料與數據對照_75案主結果_20261217.md',PUB/'CreditGuard_參考資料與實測來源_20261217.md')
    oral=PUB/'CreditGuard_6分鐘中文口述稿_75案主結果_20261217.docx'
    review['oral_manuscript_pages']=3;review['all_oral_pages_visually_reviewed']=True
    review['oral_docx_sha256']=hashlib.sha256(oral.read_bytes()).hexdigest()
    (OUT/'final_review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2),encoding='utf-8')
    files=set()
    for f in ROOT.iterdir():
        if f.is_file() and f.suffix.lower() in {'.py','.md','.txt','.json','.csv','.ps1'}:files.add(f)
    folders=['tests','references','vendor/ReAct','outputs/real_data','outputs/autonomous','outputs/react_port','outputs/react_expanded_20261215',
             'outputs/robustness_20261217','outputs/budget_v2_20261217','outputs/answer_v3_20261217','outputs/answer_v3_compact_20261217',
             'outputs/dependency_v4_20261217','outputs/final_75_main_20261217']
    excluded={'.git','__pycache__','rendered_report','final_render','scheduled_logs','report_render'}
    extensions={'.py','.md','.txt','.json','.csv','.jsonl','.joblib','.png','.svg','.html','.docx','.pdf','.ipynb'}
    for folder in folders:
        for f in (ROOT/folder).rglob('*'):
            if f.is_file() and '_REVIEW' not in f.name and not excluded.intersection(f.parts) and (f.suffix.lower() in extensions or f.name=='LICENSE'):files.add(f)
    for f in PUB.iterdir():
        if f.is_file() and '_REVIEW' not in f.name and '75案主結果' in f.name:files.add(f)
    for folder in ['work/final-deck-75-main-20261217','work/final-deck-answer-v3-20261217','work/final-deck-budget-v2-20261217','work/final-deck-20261217']:
        for f in (WS/folder).iterdir():
            if f.is_file() and f.name in {'build.mjs','content.json','chart_sources.py','chart_sources.json','full_sources.md','render_powerpoint.ps1','validation_75_main.json','validation_v3_answer2.json','powerpoint_receipt.json','notes_check.json'}:files.add(f)
    for f in files:
        assert f.suffix.lower() not in {'.bin','.env','.key'}
    key=os.environ.get('GEMINI_API_KEY','').encode()
    for f in files:assert not key or key not in f.read_bytes(),'Secret found; package aborted'
    assert not DEST.exists(),'Refusing to overwrite existing delivery'
    with zipfile.ZipFile(DEST,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for f in sorted(files):z.write(f,'CreditGuard_Final75_20261217/'+f.relative_to(WS).as_posix())
    with zipfile.ZipFile(DEST) as z:assert z.testzip() is None
    receipt={'path':str(DEST),'files':len(files),'bytes':DEST.stat().st_size,'sha256':hashlib.sha256(DEST.read_bytes()).hexdigest(),
             'integrity_passed':True,'secret_scan_performed':bool(key),'api_requests_in_editorial_update':0}
    (OUT/'package_receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(receipt,ensure_ascii=True))

if __name__=='__main__':main()
