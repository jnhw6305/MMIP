"""Record completed local review and verify speaker-note/source preservation."""
import hashlib
import json
from pathlib import Path
import shutil
import zipfile
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parent
WS=ROOT.parent
OUT=ROOT/'outputs/robustness_20261217'
DECK=WS/'work/final-deck-20261217'
PUB=WS/'outputs/final_presentation_20261217'
PPT=PUB/'CreditGuard_期末實測成果_20261217_v2.pptx'
shutil.copyfile(DECK/'full_sources.md',PUB/'CreditGuard_參考資料與實測來源_20261217.md')
with zipfile.ZipFile(PPT) as z:
    names=[n for n in z.namelist() if n.startswith('ppt/notesSlides/notesSlide') and n.endswith('.xml')]
    assert len(names)==13
    texts=[' '.join(ET.fromstring(z.read(n)).itertext()) for n in names]
    assert all('Sources' in t for t in texts)
    assert any('117' in t and '120' in t for t in texts)
    assert any('9步' in t or '九步' in t for t in texts)
notes={'slides':13,'all_notes_have_sources':True,'new_omission_finding_in_notes':True,'planned_seconds':325}
(DECK/'notes_check.json').write_text(json.dumps(notes,ensure_ascii=False,indent=2),encoding='utf-8')
files=[OUT/'CreditGuard_Final_Report_Robustness_20261217.docx',OUT/'CreditGuard_Final_Report_Robustness_20261217.pdf',PPT,PPT.with_suffix('.pdf')]
receipt={'all_report_pages_visually_reviewed':True,'all_presentation_slides_visually_reviewed':True,
         'report_pages':24,'presentation_slides':13,'review':'All pages and native PowerPoint slide exports inspected; report figure legend corrected and page 20 rechecked. Final Word repagination remains 24 pages.',
         'notes':notes,'files':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
(OUT/'final_review.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(notes,ensure_ascii=False))
