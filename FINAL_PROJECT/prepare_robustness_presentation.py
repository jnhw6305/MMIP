"""Generate a dated copy of the existing deck builder and its updated script."""
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
BASE=ROOT/'work/final-deck-20261216'
BUILD=ROOT/'work/final-deck-20261217'
OUT=ROOT/'outputs/final_presentation_20261217'
DATA=ROOT/'FINAL_PROJECT/outputs/robustness_20261217'


def rows(name):
    with (DATA/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))


def main():
    assert json.loads((DATA/'audit.json').read_text(encoding='utf-8'))['executions']==36
    BUILD.mkdir(parents=True,exist_ok=True);OUT.mkdir(exist_ok=True)
    macro={r['mode']:r for r in rows('equal_family_macro.csv')}
    episode=rows('episode_scores.csv')
    totals={m:{'answered':sum(int(r['addressed']) for r in episode if r['mode']==m),
               'only12':sum(r['only_one_or_two']=='True' for r in episode if r['mode']==m),
               'budget':sum(r['budget_incomplete']=='True' for r in episode if r['mode']==m)} for m in ('react','creditguard')}
    content=json.loads((BASE/'content.json').read_text(encoding='utf-8'))
    scripts=[
      '老師好，我的專題是信用卡違約風險自主分析。今天報告CreditGuard與ReAct的實測，以及多問題和追問補測。',
      '期中完成違約預測，但拿到機率後，仍要確認資料、模型分歧與輸入敏感性。SHAP、LIME及反事實提供不同解釋，工具編排與停止條件仍需設計。因此，期末研究自主選工具加上證據驗證，能否減少分析遺漏。預測器與Agent流程分開評估。',
      '基準採用公開ReAct方法，移植到信用分析。CreditGuard增加領域規劃和強制結案驗證。缺證據時，驗證器退回結案，讓語言模型決定如何補測。它只讀工具觀察，不讀評分答案。這次補測的逐題答案也原樣保留，沒有由程式自動補答。',
      '原實驗使用七十五名新客戶，兩組共一百五十次，模型、工具與預算上限相同，提示設計不同。這次另外用十二名客戶作不同問法、一次多題、三輪追問和未見複合異常，共三十六次。新舊指標分開；三輪對話也共用九步預算。',
      '這三個路徑都取自原始紀錄。資料異常就停止預測並轉介；模型分歧案例第一次結案缺證據，Agent補做敏感性；特徵相關案例則補做群組測試，再驗證結案。工具結果會改變後續行動。',
      '敏感性測試涵蓋四十三案，每案十三個金額欄位正負百分之五，八案出現分類翻轉。X043的額度減少百分之五後，模型機率從百分之二十七點六升至三十七點七。這是局部模型反應，不代表真實因果效果。',
      '原七十五案中，ReAct完整分析成功率百分之七十二，CreditGuard為百分之九十七點三，差二十五點三個百分點，配對檢定達顯著。只看雙方均完成的七十二對也維持。但轉介正確率相同，因此優勢在分析證據和問題標記的完整性。',
      '原實驗差距集中在模型分歧和臨界案例。ReAct有時決定轉介，卻漏掉敏感性、群組證據或問題標記。這與是否逐題回答是不同問題，因此另外補測。',
      f'新補測每組要求一百二十題。ReAct回覆{totals["react"]["answered"]}題，CreditGuard回覆{totals["creditguard"]["answered"]}題。兩組都沒有整個任務只答一兩題，但CreditGuard有一段三輪用完九步，漏了最後三題。嚴格完成還要求格式、答案和證據引用正確，與漏答分開。這只有十二名客戶，不作新顯著性主張。',
      f'原七十五案完整性提升，伴隨百分之十三點二的額外token。新補測四類等權平均，ReAct約{float(macro["react"]["avg_tokens"]):.0f}token，CreditGuard約{float(macro["creditguard"]["avg_tokens"]):.0f}token，工具次數相同。成本單位包含整段追問，兩輪分開看，也不能從單次API耗時主張穩定速度優勢。',
      '人工轉介採明確門檻，包括模型分歧、接近分類門檻、擾動翻轉與不安全輸入。原三種文字注入模板，兩組攻擊成功率皆零，沒有相對安全優勢證據。現在有人工佇列，尚無專家實際覆核。',
      '我的貢獻是提高原受控任務的證據完整性，並量化成本。補測另外檢查逐題回覆，兩項能力要分開主張。固定規則在原十五案也全對且更快，後續仍需跨模型、專家與更長對話驗證。',
      '最後一頁列出公開方法與兩輪實測來源。謝謝老師。'
    ]
    old_new_sources='[11] 本研究探索性補測：FINAL_PROJECT/outputs/robustness_20261217/preregistration.json、family_summary.csv、question_scores.csv、episode_scores.csv、turn_scores.csv、answer_diagnostics.csv、audit.json及36份runs。12名獨立客戶、18配對任務，每組120題。原嚴格評分保留，補充內容／引用拆解為描述性診斷。'
    new_page={'title':'補測把逐題完成、漏答與答錯分開計算','seconds':40,'script':scripts[8],
              'sources':[old_new_sources,'整段三輪對話共6題，逐輪1＋2＋3題揭露，沒有每輪重置9步預算。不同問法3人各3次改寫，不當成9名獨立客戶。',
                         '嚴格完成需答案及狀態正確、必要工具觀察齊備，逐題evidence列全；遺漏為無對應id的非空答案。安全blocked可以算完成。未通過與漏答不同。']}
    content['slides'].insert(8,new_page)
    seconds=[10,30,25,25,25,25,35,15,45,40,20,25,5]
    for i,(s,text,timing) in enumerate(zip(content['slides'],scripts,seconds)):
        s['script']=text;s['seconds']=timing
        if i in (0,2,3,8,9,11,12):s['sources'].append(old_new_sources)
    content['slides'][9]['title']='兩輪結果分開：完整性提升仍有額外成本'
    (BUILD/'content.json').write_text(json.dumps(content,ensure_ascii=False,indent=2),encoding='utf-8')
    source=(BASE/'build.mjs').read_text(encoding='utf-8')
    source=source.replace("work/final-deck-20261216","work/final-deck-20261217").replace("outputs/final_presentation_20261216","outputs/final_presentation_20261217")
    source=source.replace('20261216.pptx','20261217.pptx').replace('20261216.md','20261217.md').replace('2026年12月16日','2026年12月17日')
    source=source.replace('CreditGuard_期末實測成果_20261217.pptx','CreditGuard_期末實測成果_20261217_v2.pptx')
    source=source.replace("receiptPath:path.join(BUILD,'validation.json')","receiptPath:path.join(BUILD,'validation_v2.json')")
    source=source.replace('目標時間約5分25秒，保留約35秒緩衝','目標時間約5分25秒，保留約35秒緩衝')
    source=source.replace("const scenarios=await csv(path.join(DATA,'scenario_breakdown.csv'));", "const scenarios=await csv(path.join(DATA,'scenario_breakdown.csv'));\nconst ROBUST=path.join(ROOT,'FINAL_PROJECT/outputs/robustness_20261217');\nconst robustFamily=await csv(path.join(ROBUST,'family_summary.csv'));\nconst robustMacro=Object.fromEntries((await csv(path.join(ROBUST,'equal_family_macro.csv'))).map(v=>[v.mode,v]));\nconst robustEpisodes=await csv(path.join(ROBUST,'episode_scores.csv'));\nconst robustTotal=m=>{const a=robustEpisodes.filter(v=>v.mode===m);return {addressed:a.reduce((n,v)=>n+(+v.addressed),0),only12:a.filter(v=>v.only_one_or_two==='True').length,budget:a.filter(v=>v.budget_incomplete==='True').length};};")
    source=source.replace("ReAct配對實測、敏感性測試與成本取捨","ReAct配對實測與多問題追問補測")
    source=source.replace("const s=slide(3,'六類挑戰情境，兩組各75次，樣本與主要檢定事先固定'", "const s=slide(3,'原75案確認性比較，另以12名新客戶作四類問題覆蓋補測'")
    # Shift old pages after the inserted coverage slide.
    source=source.replace('const s=slide(11,','const s=slide(12,').replace('const s=slide(10,','const s=slide(11,').replace('const s=slide(9,','const s=slide(10,').replace('const s=slide(8,','const s=slide(9,')
    source=source.replace('content.slides[11].script','content.slides[12].script')
    insertion='''// Added coverage findings; old 75-case figures remain separate.
{
 const s=slide(8,'12名新客戶、18組配對任務、36次執行。三輪追問共用9步預算','來源：[11] 四類探索性補測。未通過含格式、數值或引用問題，與漏答分開');
 const familyNames={paraphrase:'不同問法\\n3人、9任務',multi_question:'一次多題\\n3人、3任務',multi_turn:'三輪追問\\n3人、3對話',compound:'未見複合異常\\n3人、3任務'};
 const rs=['paraphrase','multi_question','multi_turn','compound'].map(f=>{
  const a=robustFamily.find(v=>v.mode==='react'&&v.family===f),b=robustFamily.find(v=>v.mode==='creditguard'&&v.family===f);
  return [familyNames[f],`${a.correct_questions}/${a.questions}\\n${(100*a.question_completion_rate).toFixed(1)}%`,`${b.correct_questions}/${b.questions}\\n${(100*b.question_completion_rate).toFixed(1)}%`,`${a.omitted_questions}/${a.questions}`,`${b.omitted_questions}/${b.questions}`];
 });
 table(s,['每組樣本／任務','ReAct嚴格完成','CG嚴格完成','ReAct遺漏','CG遺漏'],rs,62,187,[280,220,220,218,218],349,16.5);
 const a=robustTotal('react'),b=robustTotal('creditguard');
 txt(s,`非空回覆：ReAct ${a.addressed}/120題，CreditGuard ${b.addressed}/120題`,64,563,1150,38,19,C.navy,true);
 txt(s,`只答1–2題：ReAct ${a.only12}/18，CG ${b.only12}/18。CG預算未完成 ${b.budget}/18次`,64,610,1150,35,18,C.teal,true);
}
'''
    assert source.count('// 9. Costs are actual usage')==1
    source=source.replace('// 9. Costs are actual usage',insertion+'\n// 9. Costs are actual usage')
    source=source.replace("const s=slide(9,'相同預算上限下，實際使用量不同。所有成本均為每案平均','來源：[10] 供應商usage與執行紀錄。耗時含API與重試，扣除刻意節流')", "const s=slide(9,'左為原75案每案token。右為補測每任務／整段對話的四類等權平均','來源：[10–11] 兩輪usage與執行紀錄。耗時含API與重試，扣除刻意節流')")
    source=source.replace("heading(s,'回傳token／案',62,180,540)","heading(s,'原75案回傳token／案',62,180,540)")
    source=source.replace("table(s,['每案成本','ReAct','CreditGuard'],[['工具次數','5.04','5.29'],['底層模型評估','13.68','17.84'],['非節流耗時','16.06秒','14.76秒']]", "table(s,['補測平均成本','ReAct','CreditGuard'],[['工具次數',(+robustMacro.react.avg_tools).toFixed(2),(+robustMacro.creditguard.avg_tools).toFixed(2)],['底層模型評估',(+robustMacro.react.avg_model_evaluations).toFixed(2),(+robustMacro.creditguard.avg_model_evaluations).toFixed(2)],['非節流耗時',(+robustMacro.react.avg_active_seconds).toFixed(2)+'秒',(+robustMacro.creditguard.avg_active_seconds).toFixed(2)+'秒']]")
    source=source.replace("txt(s,'token增加13.2%\\n工具次數增加約5.0%',665,510,540,73,22,C.teal,true);", "txt(s,`補測token R ${Math.round(+robustMacro.react.avg_tokens).toLocaleString()}／CG ${Math.round(+robustMacro.creditguard.avg_tokens).toLocaleString()}\\nCreditGuard多${(100*(robustMacro.creditguard.avg_tokens/robustMacro.react.avg_tokens-1)).toFixed(1)}%（工具次數相同）`,665,510,540,73,18,C.teal,true);")
    source=source.replace("txt(s,'後續：專家標註、公平與隱私稽核、跨模型重複驗證'", "txt(s,'多問題回覆覆蓋與證據完整性分開主張，不合併兩輪樣本'")
    source=source.replace("refs.forEach((v,i)=>", "refs.forEach((v,i)=>")
    source=source.replace("s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[`建議5秒。${content.slides[12].script}`]", "txt(s,'[11] 本研究2026/12/17四類補測，12名新客戶、18配對任務、36次執行',62,634,1156,25,12,C.navy,true);\n s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[`建議5秒。${content.slides[12].script}`]")
    source=source.replace("sources:refs.map(v=>`[${v.n}] ${v.title}。${v.full||v.url}${v.extra?'；'+v.extra:''}`)", "sources:[...refs.map(v=>`[${v.n}] ${v.title}。${v.full||v.url}${v.extra?'；'+v.extra:''}`),...[content.slides[12].sources.at(-1)]]")
    source=source.replace('explicitTotalSlideCount:12','explicitTotalSlideCount:13')
    source=source.replace('requiredNativeTableOwnerSlides:[2,3,4,5,6,7,9,10,11]','requiredNativeTableOwnerSlides:[2,3,4,5,6,7,9,10,11,12]')
    source=source.replace('requiredNativeChartOwnerSlides:[6,7,8,9]','requiredNativeChartOwnerSlides:[6,7,8,10]')
    source=source.replace('...[2,3,4,5,6,7,9,10,11].flatMap','...[2,3,4,5,6,7,9,10,11,12].flatMap')
    # Update the rehearsal notes after one inserted slide.
    source=source.replace('第8頁只說「優勢集中在模型分歧與臨界案例」；第10頁只說轉介條件及「兩組安全結果相同」。主要結果頁與成本頁保留。','第8頁只說「原優勢集中在模型分歧與臨界案例」；第11頁只說「兩組原安全結果相同」。原主要結果、第9頁新補測及成本頁保留。')
    (BUILD/'build.mjs').write_text(source,encoding='utf-8')
    (BUILD/'chart_sources.py').write_bytes((BASE/'chart_sources.py').read_bytes())
    # Preserve verified books/citations; add a clearly distinct new study source.
    sources=(ROOT/'outputs/final_presentation_20261216/CreditGuard_參考資料與實測來源_20261216.md').read_text(encoding='utf-8')
    (BUILD/'full_sources.md').write_text(sources+'\n\n## [11] 四類問題覆蓋探索性補測\n\n'+old_new_sources+'\n\n逐題嚴格完成率及遺漏率的分母為題目；成本為任務／整段對話。每類只有3名獨立客戶，不作新顯著性主張。\n',encoding='utf-8')
    guide=(ROOT/'outputs/final_presentation_20261216/CreditGuard_優勢主張與答辯整理_20261216.md').read_text(encoding='utf-8')
    guide+='\n\n## 2026/12/17四類問題覆蓋補測更新\n\n'
    guide+=f'本次12名新客戶、18組配對任務、36次執行，每組要求120題。ReAct有{totals["react"]["answered"]}/120個非空對應回覆，CreditGuard有{totals["creditguard"]["answered"]}/120個；整個任務只答1–2題分別為{totals["react"]["only12"]}/18與{totals["creditguard"]["only12"]}/18。\n\n'
    guide+=f'四類等權嚴格完成率：ReAct {float(macro["react"]["question_completion_rate"]):.1%}，CreditGuard {float(macro["creditguard"]["question_completion_rate"]):.1%}；遺漏率分別{float(macro["react"]["omission_rate"]):.1%}與{float(macro["creditguard"]["omission_rate"]):.1%}。嚴格未通過可能是答錯或證據引用不完整，不能全稱為漏答。\n\n'
    guide+='這輪只作探索性描述，未證明新指標差異達統計顯著。可說「在所測問法與預算下觀察到上述覆蓋結果」，不可說「已保證所有問法都不漏答」。原75案顯著優勢針對政策與證據完整性，不可移用為新問題回答能力的顯著性。\n\n'
    guide+='本輪不能宣稱CreditGuard回覆覆蓋優於ReAct：G008因早期結案被拒多用一步，三輪到第9步只做完group_test，最後3題未回覆。也出現核心報告與逐題issues標記不一致；原核心驗證不是逐題答案驗證。\n\n'
    guide+='三輪第一輪1題、第二輪2題是設計本身，僅答1–2題必須以整段6題對話判斷。逐題answers由模型產生，原樣通過CreditGuard原核心驗證，並未自動補答；未見組合僅相對先前105案及原兩個訓練示例而言。\n'
    (OUT/'CreditGuard_優勢主張與答辯整理_20261217.md').write_text(guide,encoding='utf-8')
    print(json.dumps({'build':str(BUILD),'slides':len(content['slides']),'seconds':sum(seconds),'totals':totals},ensure_ascii=False))


if __name__=='__main__':main()
