"""Archive code, evidence and reviewed updated deliverables; excludes credentials."""
import hashlib
import json
import os
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parent
WORKSPACE=ROOT.parent
OUT=ROOT/'outputs/robustness_20261217'
DEST=WORKSPACE/'outputs/CreditGuard_多問題與追問補測成果_20261217.zip'


def main():
    review=json.loads((OUT/'final_review.json').read_text(encoding='utf-8'))
    assert review['all_report_pages_visually_reviewed'] and review['all_presentation_slides_visually_reviewed']
    files=set()
    for file in ROOT.iterdir():
        if file.is_file() and file.suffix.lower() in {'.py','.md','.txt','.json','.csv','.ps1'}:files.add(file)
    for folder in ['tests','references','vendor/ReAct','outputs/real_data','outputs/react_port','outputs/autonomous',
                   'outputs/react_expanded_20261215','outputs/robustness_20261217']:
        for file in (ROOT/folder).rglob('*'):
            if not file.is_file() or any(p in {'.git','__pycache__','rendered_report','final_render','scheduled_logs','report_render'} for p in file.parts):continue
            if file.suffix.lower() in {'.py','.md','.txt','.json','.csv','.jsonl','.joblib','.png','.svg','.html','.docx','.pdf','.ipynb'} or file.name=='LICENSE':files.add(file)
    for folder in ['work/final-deck-20261216','work/final-deck-20261217','outputs/final_presentation_20261217']:
        for file in (WORKSPACE/folder).iterdir():
            if file.is_file() and (folder.startswith('outputs/') or file.name in {'build.mjs','content.json','chart_sources.py','chart_sources.json','full_sources.md','validation.json','validation_v2.json','powerpoint_receipt.json','notes_check.json'}):files.add(file)
    key=os.environ.get('GEMINI_API_KEY','').encode()
    for file in files:
        assert not key or key not in file.read_bytes(),'Secret value found; archive aborted'
    assert not DEST.exists(),'Refusing to overwrite delivered archive'
    with zipfile.ZipFile(DEST,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for file in sorted(files):archive.write(file,'MMIP_Final_20261217/'+file.relative_to(WORKSPACE).as_posix())
    with zipfile.ZipFile(DEST) as archive:assert archive.testzip() is None
    receipt={'package':str(DEST),'files':len(files),'bytes':DEST.stat().st_size,
             'sha256':hashlib.sha256(DEST.read_bytes()).hexdigest(),'zip_integrity_passed':True,
             'secret_value_scan_performed':bool(key),'credential_files_included':False}
    (OUT/'package_receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(receipt,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
