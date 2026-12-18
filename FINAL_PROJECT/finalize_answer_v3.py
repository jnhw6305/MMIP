"""Finalize only after all exported report pages and PowerPoint slides are reviewed."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import zipfile
import xml.etree.ElementTree as E

ROOT=Path(__file__).resolve().parent;WS=ROOT.parent
OUT=ROOT/'outputs/answer_v3_20261217';COMPACT=ROOT/'outputs/answer_v3_compact_20261217'
BUILD=WS/'work/final-deck-answer-v3-20261217';PUB=WS/'outputs/final_presentation_answer_v3_20261217'

def main():
    p=argparse.ArgumentParser();p.add_argument('--reviewed-report-pages',type=int,required=True);p.add_argument('--reviewed-slides',type=int,required=True);p.add_argument('--pptx');a=p.parse_args()
    assert a.reviewed_slides==13 and a.reviewed_report_pages==len(list((OUT/'report_render').glob('page-*.png')))
    for folder,n in [(OUT,24),(COMPACT,12)]:assert json.loads((folder/'audit.json').read_text(encoding='utf-8'))['executions']==n
    files=[]
    for ext in ['.docx','.pdf']:
        source=OUT/('CreditGuard_Final_Report_AnswerV3_20261217_REVIEW'+ext);target=OUT/('CreditGuard_Final_Report_AnswerV3_20261217'+ext)
        shutil.copyfile(source,target);assert source.read_bytes()==target.read_bytes();files.append(target)
    source=Path(a.pptx) if a.pptx else PUB/'CreditGuard_期末實測成果_20261217_answer_v3_REVIEW.pptx'
    for ext in ['.pptx','.pdf']:
        target=PUB/('CreditGuard_期末實測成果_20261217_answer_v3'+ext)
        shutil.copyfile(source.with_suffix(ext),target);assert source.with_suffix(ext).read_bytes()==target.read_bytes();files.append(target)
    with zipfile.ZipFile(next(f for f in files if f.suffix=='.pptx')) as z:
        names=[n for n in z.namelist() if n.startswith('ppt/notesSlides/notesSlide') and n.endswith('.xml')]
        texts=[' '.join(E.fromstring(z.read(n)).itertext()) for n in names]
        assert len(texts)==13 and all('Sources' in t for t in texts)
        assert any('同編譯層' in t and '六名新客戶' in t for t in texts)
        assert any('硬上限' in t or '停止門檻' in t for t in texts)
    note={'slides':13,'all_notes_have_sources':True,'program_assistance_and_controls_disclosed':True,'planned_seconds':325}
    (BUILD/'notes_check.json').write_text(json.dumps(note,ensure_ascii=False,indent=2),encoding='utf-8')
    sources=(WS/'work/final-deck-20261217/full_sources.md').read_text(encoding='utf-8')
    sources+='\n\n## [12]v2多輪預算修正\n\nFINAL_PROJECT/outputs/budget_v2_20261217/，6名新客戶的嚴格完成率為ReAct63.9%、v2 38.9%，逐題數據及原提案保留。'
    sources+='\n\n## [13]v3逐題證據編譯\n\n'+(OUT/'REPORT_SECTION.md').read_text(encoding='utf-8')
    sources+='\n\n## [14]v3.1精簡版獨立新客戶確認\n\n'+(COMPACT/'REPORT_SECTION.md').read_text(encoding='utf-8')
    sources+='\n\n最新版第9頁採精簡版6人與離線控制，第10頁為精簡版實際成本；初版12人、原v2及原75案分別保留，不合併。原ReAct來源為作者固定commit方法移植，非原HotpotQA分數重現。'
    (PUB/'CreditGuard_參考資料與實測來源_20261217.md').write_text(sources,encoding='utf-8')
    claims='''# 對老師的優勢主張與界線

可以主張：在本輪固定工具與公開政策下，答案契約、逐題證據依賴與明確揭露的編譯層改善交付一致性；每筆改動可回溯至模型原提案與實際工具輸出。精簡版在另外6名新客戶測試，實際預算、漏答及嚴格完成數據依REPORT_SECTION.md列出。

必須同時說明：同編譯層ReAct控制可能得到相同效果，因此不能將程式協助當作CreditGuard自主規劃或LLM推理較強的證據。v3原始提案只是已接受回覆的編譯前診斷，非獨立無編譯消融。原始ReAct與編譯後系統比較的是整體工程流程。

不能主張：違約預測Accuracy達100%、所有客戶永遠不漏答、4萬token是程式保證的硬上限、全面優於公開Agent。不同版本使用不同新客戶，不能把歷次百分比直接相減當作同案例改善量。原75案、初版v3的12人及精簡版6人分開呈現。

可口述：「我的改進是將語言模型的工具規劃與可驗證的答案交付分開。模型仍判斷題意與選工具，但數值、格式及引用由已執行工具的證據編譯，並保留原提案。對照實驗也讓ReAct使用相同編譯層，避免把程式幫助誤稱為模型能力。」
'''
    (PUB/'CreditGuard_優勢主張與答辯整理_20261217.md').write_text(claims,encoding='utf-8')
    review={'all_report_pages_visually_reviewed':True,'all_presentation_slides_visually_reviewed':True,'report_pages':a.reviewed_report_pages,'presentation_slides':13,
            'renderers':['Microsoft Word PDF export and Poppler','Microsoft PowerPoint native PNG/PDF export'],
            'notes':note,'files':{str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in files},
            'scope':'24 initial and12 compact executions kept separate; raw/compiled attribution and token overruns disclosed.'}
    (OUT/'final_review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'final_files':len(files),'report_pages':a.reviewed_report_pages,'slides':13},ensure_ascii=True))

if __name__=='__main__':main()
