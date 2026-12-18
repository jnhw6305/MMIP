"""Copy visually approved artifacts unchanged and record final hashes."""
import hashlib
import json
from pathlib import Path
import shutil
import zipfile
import xml.etree.ElementTree as E

ROOT=Path(__file__).resolve().parent;WS=ROOT.parent
OUT=ROOT/'outputs/budget_v2_20261217';PUB=WS/'outputs/final_presentation_budget_v2_20261217'
BUILD=WS/'work/final-deck-budget-v2-20261217'
audit=json.loads((OUT/'audit.json').read_text(encoding='utf-8'));assert audit['executions']==18
files=[]
for suffix in ['.docx','.pdf']:
    source=OUT/('CreditGuard_Final_Report_BudgetV2_20261217_REVIEW'+suffix)
    target=OUT/('CreditGuard_Final_Report_BudgetV2_20261217'+suffix)
    shutil.copyfile(source,target);assert source.read_bytes()==target.read_bytes();files.append(target)
for suffix in ['.pptx','.pdf']:
    source=PUB/('CreditGuard_期末實測成果_20261217_budget_v2_REVIEW3'+suffix)
    target=PUB/('CreditGuard_期末實測成果_20261217_budget_v2'+suffix)
    shutil.copyfile(source,target);assert source.read_bytes()==target.read_bytes();files.append(target)
ppt=next(p for p in files if p.suffix=='.pptx')
with zipfile.ZipFile(ppt) as z:
    names=[n for n in z.namelist() if n.startswith('ppt/notesSlides/notesSlide') and n.endswith('.xml')]
    texts=[' '.join(E.fromstring(z.read(n)).itertext()) for n in names]
    assert len(texts)==13 and all('Sources' in t for t in texts)
    assert any('沒有證實整體品質優勢' in t and '14' in t and '23' in t for t in texts)
notes={'slides':13,'all_notes_have_sources':True,'negative_holdout_result_disclosed':True,'planned_seconds':325}
(BUILD/'notes_check.json').write_text(json.dumps(notes,ensure_ascii=False,indent=2),encoding='utf-8')
sources=(WS/'work/final-deck-20261217/full_sources.md').read_text(encoding='utf-8')
sources+='\n\n## 最新版來源對照\n\n第9–10頁使用[12]新版多輪預算修正；第7–8、12頁的75案為[10]原版結果，不能互相替代。\n\n## [12]多輪預算修正實測\n\n'+(OUT/'REPORT_SECTION.md').read_text(encoding='utf-8')
(PUB/'CreditGuard_參考資料與實測來源_20261217.md').write_text(sources,encoding='utf-8')
receipt={'all_report_pages_visually_reviewed':True,'all_presentation_slides_visually_reviewed':True,
         'report_pages':26,'presentation_slides':13,'renderers':['Microsoft Word PDF export and Poppler page images','Microsoft PowerPoint native PNG export'],
         'notes':notes,'files':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
         'scope':'Original 75-case results and four-family extension retained separately. All26 report pages and13 final slides visually inspected. Holdout negative results explicit.'}
(OUT/'final_review.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'pipeline_status.json').write_text(json.dumps({'stage':'complete_reviewed','completed_executions':18,'report_pages':26,'presentation_slides':13,'requires_visual_review':False},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'final_files':len(files),'report_pages':26,'slides':13,'notes':notes},ensure_ascii=True))
