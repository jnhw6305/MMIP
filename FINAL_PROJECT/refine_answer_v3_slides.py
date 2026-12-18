"""Clarify compact-version labels and exact-test scope before final export."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent;WS=ROOT.parent;BUILD=WS/'work/final-deck-answer-v3-20261217'
content=json.loads((BUILD/'content.json').read_text(encoding='utf-8'))
content['slides'][8]['script']='v2錯在逐題格式、引用和問題代碼，v3由已執行工具編譯並保留原提案。初版十二人全部通過但有超額，所以再用六名新客戶驗證精簡版。各四十二題，ReAct通過二十八題、v3.1通過四十二題。同編譯層ReAct也通過四十二題，改善主要來自程式協助。六人p值為0.0625，尚未達顯著。'
(BUILD/'content.json').write_text(json.dumps(content,ensure_ascii=False,indent=2),encoding='utf-8')
path=BUILD/'build.mjs';text=path.read_text(encoding='utf-8')
text=text.replace('_answer_v3_REVIEW.pptx','_answer_v3_REVIEW2.pptx').replace('validation_v3_answer.json','validation_v3_answer2.json')
text=text.replace(' / v3 100.0%',' / v3.1 100.0%')
text=text.replace('來源：[13–14] 下表逐題計數，各42題；客戶等權指標另列報告，兩輪不合併','來源：[13–14] 各42題。精簡版客戶配對exact p=0.0625，探索性；兩輪不合併')
path.write_text(text,encoding='utf-8')
path=BUILD/'render_powerpoint.ps1';text=path.read_text(encoding='utf-8-sig').lstrip('\ufeff').replace('_answer_v3_REVIEW.','_answer_v3_REVIEW2.')
path.write_text(text,encoding='utf-8-sig')
print('Compact version and exact-test scope clarified in authoring sources.')
