"""Stage a credential-free reproducible release in the existing MMIP checkout."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil

ROOT=Path(__file__).resolve().parent
WS=ROOT.parent
REPO=WS/'MMIP-source'
DEST=REPO/'FINAL_PROJECT'
EXCLUDE={'__pycache__','.git','.venv','render','rendered_report','final_render','scheduled_logs','report_render','recordings','reproduced'}
SUFFIX={'.py','.md','.txt','.json','.csv','.jsonl','.joblib','.png','.svg','.html','.css','.js','.mjs','.docx','.pdf','.ipynb','.pptx','.yaml','.yml','.ps1'}
def main():
    if DEST.exists():raise RuntimeError('Release destination already exists; inspect before updating.')
    files=set()
    for file in ROOT.iterdir():
        if file.is_file() and (file.suffix.lower() in SUFFIX or file.name in {'Dockerfile','.gitignore','.dockerignore','.env.example'}):files.add(file)
    folders=['tests','references','vendor','demo','outputs/real_data','outputs/autonomous','outputs/react_port','outputs/react_expanded_20261215','outputs/robustness_20261217','outputs/budget_v2_20261217','outputs/answer_v3_20261217','outputs/answer_v3_compact_20261217','outputs/dependency_v4_20261217','outputs/final_75_main_20261217','outputs/live_app_validation','outputs/live_preview_20261218']
    for folder in folders:
        for file in (ROOT/folder).rglob('*'):
            if file.is_file() and not EXCLUDE.intersection(file.relative_to(ROOT).parts) and '_REVIEW' not in file.name and (file.suffix.lower() in SUFFIX or file.name=='LICENSE'):files.add(file)
    presentations=WS/'outputs/final_presentation_75_main_20261217'
    mapping=[(file,DEST/file.relative_to(ROOT)) for file in sorted(files)]
    mapping += [(file,DEST/'deliverables'/file.name) for file in presentations.iterdir() if file.is_file() and '75案主結果' in file.name and '_REVIEW' not in file.name and file.suffix in {'.pptx','.pdf','.docx','.md'}]
    for folder in ['final-deck-75-main-20261217','final-deck-answer-v3-20261217','final-deck-budget-v2-20261217','final-deck-20261217']:
        for file in (WS/'work'/folder).iterdir():
            if file.is_file() and file.name in {'build.mjs','content.json','chart_sources.py','chart_sources.json','full_sources.md','render_powerpoint.ps1','validation_75_main.json','powerpoint_receipt.json','notes_check.json'}:
                mapping.append((file,REPO/'work'/folder/file.name))
    key=os.environ.get('GEMINI_API_KEY','').encode()
    manifest=[]
    for source,target in mapping:
        data=source.read_bytes()
        if (key and key in data) or re.search(rb'AIza[0-9A-Za-z_-]{35}',data):raise RuntimeError('Credential-like bytes detected; publication aborted.')
        if len(data)>=100*1024*1024:raise RuntimeError('File exceeds GitHub limit; publication aborted.')
        manifest.append({'path':target.relative_to(REPO).as_posix(),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
    for source,target in mapping:
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    output=ROOT/'outputs/github_release_20261218'
    output.mkdir(exist_ok=True)
    (output/'staging_manifest.json').write_text(json.dumps({'files':manifest,'secret_scan_passed':True,'actual_environment_key_checked':bool(key),'total_bytes':sum(r['bytes'] for r in manifest),'uploaded':False},ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({'staged_files':len(manifest),'bytes':sum(r['bytes'] for r in manifest),'secret_scan_passed':True,'destination':str(DEST)}))
if __name__=='__main__':main()
