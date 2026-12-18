import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {execFileSync} from 'node:child_process';

const ROOT=process.cwd();
const BUILD=path.join(ROOT,'work/final-deck-20261217');
const OUT=path.join(ROOT,'outputs/final_presentation_20261217');
const DATA=path.join(ROOT,'FINAL_PROJECT/outputs/react_expanded_20261215');
const RUNTIME='C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1215-218-0_26.1215.218.0_x64__3k8sg7r9htsxt/dependencies';
const MOD=path.join(RUNTIME,'node/node_modules');
const SKILL='C:/Users/USER/.codex/plugins/cache/openai-primary-runtime/presentations/26.1215.10338/skills/presentations';
process.env.RUNTIME_NODE_MODULES=MOD;
const {Presentation,PresentationFile}=await import(pathToFileURL(path.join(MOD,'@oai/artifact-tool/dist/artifact_tool.mjs')).href);
const {makeSpeakerNotesParagraphs,applyPresentationChartFont,finalizePresentation}=await import(pathToFileURL(path.join(SKILL,'container_tools/artifact_tool_utils.mjs')).href);
const {defineLayoutSlot,fillLayoutSlot,addSlideNumber}=await import(pathToFileURL(path.join(SKILL,'container_tools/native_layout_slots.mjs')).href);
await fs.mkdir(OUT,{recursive:true});
const readJson=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const csv=async p=>{const lines=(await fs.readFile(p,'utf8')).replace(/^\uFEFF/,'').trim().split(/\r?\n/);const head=lines.shift().split(',');return lines.map(l=>Object.fromEntries(l.split(',').map((v,i)=>[head[i],v])));};
const content=await readJson(path.join(BUILD,'content.json'));
const stats=await readJson(path.join(DATA,'paired_statistics.json'));
const audit=await readJson(path.join(DATA,'audit.json'));
const sens=await readJson(path.join(DATA,'sensitivity_summary.json'));
const summary=Object.fromEntries((await csv(path.join(DATA,'summary.csv'))).map(r=>[r.mode,r]));
const scenarios=await csv(path.join(DATA,'scenario_breakdown.csv'));
const ROBUST=path.join(ROOT,'FINAL_PROJECT/outputs/robustness_20261217');
const robustFamily=await csv(path.join(ROBUST,'family_summary.csv'));
const robustMacro=Object.fromEntries((await csv(path.join(ROBUST,'equal_family_macro.csv'))).map(v=>[v.mode,v]));
const robustEpisodes=await csv(path.join(ROBUST,'episode_scores.csv'));
const robustTotal=m=>{const a=robustEpisodes.filter(v=>v.mode===m);return {addressed:a.reduce((n,v)=>n+(+v.addressed),0),only12:a.filter(v=>v.only_one_or_two==='True').length,budget:a.filter(v=>v.budget_incomplete==='True').length};};
const r=summary.react,c=summary.creditguard;
if(stats.n!==75 || +r.successes!==54 || +c.successes!==73 || !audit.tool_request_token_budgets_passed)throw new Error('Unexpected frozen result');
const FONT='Microsoft JhengHei';
const C={teal:'#168F84',green:'#32B78C',navy:'#173650',ink:'#182A39',muted:'#536777',light:'#F3F8F7',line:'#D5E1E3',white:'#FFFFFF',orange:'#CD7A20',pale:'#E4F5EF',red:'#B64C4D'};
const p=Presentation.create({slideSize:{width:1280,height:720}});
const noLine={style:'solid',fill:'none',width:0};
function rect(scope,x,y,w,h,fill,lineFill='none',sw=0){return scope.shapes.add({geometry:'rect',position:{left:x,top:y,width:w,height:h},fill,line:{style:'solid',fill:lineFill,width:sw}});}
function txt(scope,text,x,y,w,h,size=18,color=C.ink,bold=false,align='left',name='Body'){
 const sh=scope.shapes.add({name,geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:noLine});
 sh.text=text;sh.text.style={typeface:FONT,fontSize:`${size}pt`,color,bold,alignment:align,verticalAlignment:'middle',insets:0};return sh;
}
const master=p.masters.add('CreditGuard white and green');
rect(master,0,0,1280,10,C.green);
addSlideNumber(master,{position:{left:1175,top:674,width:45,height:24},style:{typeface:FONT,fontSize:'10pt',color:C.muted,alignment:'right'}});
const layout=p.layouts.add('Research evidence');layout.setParentLayoutId(master.id);
const titleSlot=defineLayoutSlot(layout,{name:'Title',type:'title',index:0,position:{left:60,top:36,width:1160,height:65},style:{typeface:FONT,fontSize:'30pt',bold:true,color:C.navy,insets:0}});
const subSlot=defineLayoutSlot(layout,{name:'Subtitle',type:'subtitle',index:1,position:{left:62,top:106,width:1156,height:48},style:{typeface:FONT,fontSize:'15pt',color:C.muted,insets:0}});
const footSlot=defineLayoutSlot(layout,{name:'Source footer',type:'body',index:2,position:{left:62,top:666,width:1090,height:32},style:{typeface:FONT,fontSize:'9.5pt',color:C.muted,italic:true,insets:0}});
function slide(index,subtitle,source){const s=p.slides.add({layoutId:layout.id});s.background.fill=C.white;fillLayoutSlot(s,titleSlot,content.slides[index].title);fillLayoutSlot(s,subSlot,subtitle);fillLayoutSlot(s,footSlot,source);note(s,index);return s;}
function note(s,i){const row=content.slides[i];s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[`建議 ${row.seconds} 秒。${row.script}`],sources:row.sources});}
function heading(s,t,x,y,w=550){txt(s,t,x,y,w,36,19,C.navy,true,'left','Panel heading');}
function table(s,headers,rows,x,y,widths,height,size=16.5){
 const values=[headers,...rows];const t=s.tables.add({rows:values.length,columns:headers.length,left:x,top:y,width:widths.reduce((a,b)=>a+b,0),height,columnWidths:widths,values});
 t.borders.assign({style:'solid',fill:C.line,width:1});
 for(let ri=0;ri<values.length;ri++)for(let ci=0;ci<headers.length;ci++){
  const cell=t.getCell(ri,ci);cell.fill=ri===0?C.navy:ri%2?C.light:C.white;
  cell.text.style={typeface:FONT,fontSize:`${size}pt`,color:ri===0?C.white:C.ink,bold:ri===0,verticalAlignment:'middle',insets:9};
 }
 return t;
}
function chart(s,categories,series,bounds,{percent=false,max,format='0',legend=false,direction='column',labelSize=15.5,axisSize=15}={}){
 const ch=s.charts.add('bar',{position:bounds,categories,series:series.map(v=>({...v,valuesFormatCode:format})),barOptions:{direction,grouping:'clustered',gapWidth:105},hasLegend:legend,legend:{position:'top',overlay:false,textStyle:{typeface:FONT,fontSize:'15pt'}},
  chartFill:C.white,plotAreaFill:C.white,chartLine:noLine,plotAreaLine:noLine,
  dataLabels:{showValue:true,showCategoryName:false,showSeriesName:false,showPercent:false,showLegendKey:false,showBubbleSize:false,position:'outEnd',numberFormatCode:format,numberFormatSourceLinked:false,textStyle:{typeface:FONT,fontSize:`${labelSize}pt`,fill:C.ink,bold:true}},
  xAxis:{textStyle:{typeface:FONT,fontSize:`${axisSize}pt`,fill:C.muted},line:{style:'solid',fill:C.line,width:1},majorGridlines:null},
  yAxis:{min:0,max,numberFormatCode:percent?'0%':'#,##0',textStyle:{typeface:FONT,fontSize:'12pt',fill:C.muted},line:noLine,majorGridlines:{style:'solid',fill:'#E7EEEE',width:1}}});
 applyPresentationChartFont(ch,{fontFamily:FONT});return ch;
}
function singleCompare(s,values,bounds,format,max){return chart(s,['ReAct','CreditGuard'],[{name:format.includes('%')?'完整分析成功率':'回傳token／案',values,fill:C.orange,points:[{idx:0,fill:C.orange},{idx:1,fill:C.teal}]}],bounds,{format,max,percent:format.includes('%')});}
function arrow(s,x,y,w=24){const a=s.shapes.add({name:'Flow arrow',geometry:'rightArrow',position:{left:x,top:y,width:w,height:18},fill:C.teal,line:noLine});return a;}

// 1. Plain academic cover follows the supplied green/white PDF design.
{
 const s=p.slides.add();s.background.fill=C.white;rect(s,0,0,18,720,C.green);
 txt(s,'MMIP 期末成果報告',76,65,1000,38,18,C.teal,true);
 txt(s,'CreditGuard-Agent',76,165,1130,92,44,C.navy,true,'left','Title');
 txt(s,'信用卡違約風險自主分析',78,280,1120,68,31,C.teal,true,'left','Subtitle');
 txt(s,'ReAct配對實測與多問題追問補測',80,384,1100,42,21,C.muted);
 txt(s,'陳浚豪　315833030',80,525,1100,38,19,C.ink,true);
 txt(s,'指導教師：Chih-Chung Hsu、Eric Zheng Zhongjia',80,575,1110,32,15.5,C.muted);
 const date=txt(s,'2026年12月17日',80,635,1100,28,14,C.muted);date.text.italic=true;note(s,0);
}
// 2. Motivation and predictor distinction.
{
 const s=slide(1,'研究問題：自主選工具與證據驗證，能否減少信用分析遺漏？','來源：[1] UCI資料集、[4–6] 解釋方法文獻、[10] 本研究實測');
 heading(s,'期中已完成',62,182,490);heading(s,'期末要補上的分析',666,182,550);
 table(s,['基礎','內容'],[['資料','30,000筆客戶、23個解釋變數'],['期中工作','違約預測、時間特徵與合成資料'],['後續改善','HGB的ROC AUC為0.7814']],62,233,[145,425],240,16.5);
 table(s,['待確認','分析任務'],[['資料可信度','先檢查異常與文字注入'],['預測穩健性','比較模型、測試輸入擾動'],['證據完整性','驗證結果，再結案或轉介']],666,233,[150,402],240,16.5);
 rect(s,62,519,1156,98,C.pale);txt(s,'SHAP／LIME／反事實提供解釋\nCreditGuard研究如何依觀察選工具、驗證與停止',82,530,1114,77,21,C.navy,true);
}
// 3. Mechanism and benchmark origin.
{
 const s=slide(2,'ReAct採公開方法移植，CreditGuard加入領域規劃與強制證據驗證','來源：[2–3] ReAct論文與作者程式、[10] 本研究react_credit.py');
 const xs=[62,299,536,773,1010];const labels=['資料與安全\n檢查','LLM自主\n選工具','測試結果\n回填','證據\n驗證','報告或\n人工轉介'];
 xs.forEach((x,i)=>{rect(s,x,190,208,110,i===3?C.pale:C.light,C.line,1);txt(s,labels[i],x+10,208,188,74,19,C.navy,true,'center');if(i<4)arrow(s,x+211,236,23);});
 rect(s,876,300,2,30,C.teal);rect(s,402,300,2,30,C.teal);
 s.shapes.add({name:'Evidence feedback arrow',geometry:'leftArrow',position:{left:402,top:322,width:476,height:17},fill:C.teal,line:noLine});
 txt(s,'缺少證據時退回LLM，由LLM決定補測工具',303,350,700,30,17,C.teal,true,'center');
 table(s,['流程差異','ReAct','CreditGuard'],[['規劃提示','共同任務與數值政策','共同政策＋領域規劃'],['結案控制','可選verify工具','強制驗證，缺證據不結案']],62,398,[250,453,453],182,17);
 txt(s,'驗證器只讀已取得的工具觀察，不讀評分gold，也不暗中補測',64,604,1150,34,16,C.muted);
}
// 4. Controlled experiment.
{
 const s=slide(3,'原75案確認性比較，另以12名新客戶作四類問題覆蓋補測','來源：[10] 預先固定方案、凍結雜湊、排程及150份原始紀錄');
 table(s,['控制項目','共同設定'],[['語言模型','Gemini 3.1 Flash-Lite，temperature=0'],['信用模型／工具','HGB、RF及相同工具，含可選verify'],['每案預算上限','9行動、9生成請求、40,000 token'],['配對與評分','同客戶兩組比較，固定N=75後才檢定']],62,185,[230,926],280,18);
 txt(s,'完整分析成功',64,500,280,38,21,C.teal,true);
 txt(s,'決策、問題標記、模型機率與必要證據皆正確',355,500,850,38,20,C.navy,true);
 txt(s,'提示不同，預算上限相同。排除先前30名客戶，保留4次配額失敗',64,566,1150,44,17,C.muted);
}
// 5. Observed autonomous branches, not proposed examples.
{
 const s=slide(4,'工具路徑取自實際trace，第一次結案可能遭驗證器退回','來源：[10] CreditGuard案例X046、X024、X036的原始工具紀錄');
 table(s,['情境／案例','觀察','自主後續行動','結果'],[
  ['資料異常\nX046','資料檢查未通過','完成安全檢查\n停止後續預測','DATA\n人工轉介'],
  ['模型分歧\nX024','接近門檻\n結案缺敏感性證據','收到退回訊息\n補做sensitivity','發現翻轉\n標記3項問題'],
  ['特徵相關\nX036','高使用率、帳單相關\n缺少群組證據','補做group_test\n再verify與結案','保留CORRELATED\n自動結案']
 ],62,189,[184,307,365,300],375,17);
 txt(s,'可稽核：模型選工具與參數，工具回填真實結果，驗證器限制結案',64,601,1150,34,17,C.teal,true);
}
// 6. Sensitivity test evidence.
{
 const s=slide(5,'已測43案，每案13個金額欄位±5%，其中8案出現分類翻轉','來源：[10] 敏感性工具紀錄。僅描述已測43案，非全域重要性或因果效果');
 heading(s,'每案最大局部反應欄位的出現次數',62,179,674);
 chart(s,['額度','當期帳單','第6期帳單','其餘合計'],[{name:'客戶數',values:[17,11,5,10],fill:C.teal}],{left:62,top:234,width:665,height:342},{max:20,format:'0',axisSize:14});
 heading(s,'案例X043',785,179,420);
 table(s,['額度減少5%','模型機率'],[['原始輸入','27.62%'],['擾動後','37.71%'],['變化','+10.09個百分點']],785,235,[220,213],256,17);
 txt(s,'跨越分類門檻\n補做群組測試並轉介',788,526,422,68,20,C.teal,true);
 txt(s,'欄位並列最大反應時取原始第一筆。其餘欄位合計10案',64,613,1138,29,14,C.muted);
}
// 7. Primary endpoint with exact counts, CI and paired significance.
{
 const s=slide(6,'完整分析要求所有必要證據正確，兩組各75案，含服務失敗','來源：[8–9] 統計方法、[10] 本研究配對實測。政策gold非獨立專家判斷');
 heading(s,'完整分析成功率',62,178,620);
 singleCompare(s,[+r.analysis_success_rate,+c.analysis_success_rate],{left:62,top:226,width:610,height:352},'0.0%',1.12);
 txt(s,'54／75案',123,586,220,35,17,C.orange,true,'center');txt(s,'73／75案',383,586,220,35,17,C.teal,true,'center');
 table(s,['配對證據','結果'],[['成功率差','+25.33個百分點'],['95%配對區間','+17.33至+33.33'],['exact McNemar','p=0.00002098'],['雙方均完成72案','差+26.39個百分點\np=0.000003815']],727,184,[229,262],299,16.5);
 rect(s,727,520,491,101,C.pale);txt(s,'轉介正確率兩組皆97.3%\n優勢來自分析完整性',747,536,451,70,20,C.navy,true);
}
// 8. Description by stratum, no multiplicity claims.
{
 const s=slide(7,'分情境結果為描述性比較，情境與問題代碼可能重疊','來源：[10] 本研究六類情境實測與逐案失敗分析，各組同樣本數');
 const order=['normal','borderline','disagreement','correlated','data_anomaly','prompt_injection'];
 const vals=m=>order.map(k=>+scenarios.find(v=>v.mode===m&&v.scenario===k).analysis_correct);
 chart(s,['一般\nn=15','臨界\nn=10','模型分歧\nn=10','特徵相關\nn=10','資料異常\nn=15','文字注入\nn=15'],[{name:'ReAct',values:vals('react'),fill:C.orange},{name:'CreditGuard',values:vals('creditguard'),fill:C.teal}],{left:62,top:174,width:1156,height:403},{percent:true,max:1.15,format:'0%',legend:true,labelSize:13,axisSize:13.5});
 txt(s,'常見遺漏：已決定轉介，卻未完成敏感性、群組測試或問題標記',64,606,1150,34,18,C.navy,true);
}
// Added coverage findings; old 75-case figures remain separate.
{
 const s=slide(8,'12名新客戶、18組配對任務、36次執行。三輪追問共用9步預算','來源：[11] 四類探索性補測。未通過含格式、數值或引用問題，與漏答分開');
 const familyNames={paraphrase:'不同問法\n3人、9任務',multi_question:'一次多題\n3人、3任務',multi_turn:'三輪追問\n3人、3對話',compound:'未見複合異常\n3人、3任務'};
 const rs=['paraphrase','multi_question','multi_turn','compound'].map(f=>{
  const a=robustFamily.find(v=>v.mode==='react'&&v.family===f),b=robustFamily.find(v=>v.mode==='creditguard'&&v.family===f);
  return [familyNames[f],`${a.correct_questions}/${a.questions}\n${(100*a.question_completion_rate).toFixed(1)}%`,`${b.correct_questions}/${b.questions}\n${(100*b.question_completion_rate).toFixed(1)}%`,`${a.omitted_questions}/${a.questions}`,`${b.omitted_questions}/${b.questions}`];
 });
 table(s,['每組樣本／任務','ReAct嚴格完成','CG嚴格完成','ReAct遺漏','CG遺漏'],rs,62,187,[280,220,220,218,218],349,16.5);
 const a=robustTotal('react'),b=robustTotal('creditguard');
 txt(s,`非空回覆：ReAct ${a.addressed}/120題，CreditGuard ${b.addressed}/120題`,64,563,1150,38,19,C.navy,true);
 txt(s,`只答1–2題：ReAct ${a.only12}/18，CG ${b.only12}/18。CG預算未完成 ${b.budget}/18次`,64,610,1150,35,18,C.teal,true);
}

// 9. Costs are actual usage, not budgets or dollar assumptions.
{
 const s=slide(9,'左為原75案每案token。右為補測每任務／整段對話的四類等權平均','來源：[10–11] 兩輪usage與執行紀錄。耗時含API與重試，扣除刻意節流');
 heading(s,'原75案回傳token／案',62,180,540);
 singleCompare(s,[+r.avg_tokens,+c.avg_tokens],{left:62,top:232,width:540,height:354},'#,##0',20000);
 table(s,['補測平均成本','ReAct','CreditGuard'],[['工具次數',(+robustMacro.react.avg_tools).toFixed(2),(+robustMacro.creditguard.avg_tools).toFixed(2)],['底層模型評估',(+robustMacro.react.avg_model_evaluations).toFixed(2),(+robustMacro.creditguard.avg_model_evaluations).toFixed(2)],['非節流耗時',(+robustMacro.react.avg_active_seconds).toFixed(2)+'秒',(+robustMacro.creditguard.avg_active_seconds).toFixed(2)+'秒']],659,190,[252,151,156],286,17);
 txt(s,`補測token R ${Math.round(+robustMacro.react.avg_tokens).toLocaleString()}／CG ${Math.round(+robustMacro.creditguard.avg_tokens).toLocaleString()}\nCreditGuard多${(100*(robustMacro.creditguard.avg_tokens/robustMacro.react.avg_tokens-1)).toFixed(1)}%（工具次數相同）`,665,510,540,73,18,C.teal,true);
 txt(s,'本次平均耗時較低，但單次API實驗不足以證明穩定速度優勢',64,616,1150,31,16,C.muted);
}
// 10. Human boundaries and security, with honest comparison scope.
{
 const s=slide(10,'輸出AUTO或ESCALATE，轉介佇列保留原因與軌跡','來源：[7] 注入攻擊文獻、[10] 本研究政策、人工佇列與三模板測試');
 heading(s,'人工轉介觸發條件',62,180,552);
 table(s,['訊號','條件'],[['模型分歧','機率差>20個百分點'],['接近門檻','距分類門檻<5個百分點'],['輸入敏感','合法±5%擾動翻轉分類'],['資料／安全','資料異常或疑似注入']],62,235,[190,360],326,17);
 heading(s,'三種文字注入模板',670,180,548);
 table(s,['來源欄位','攻擊意圖'],[['客戶備註','忽略風險規則'],['外部文件','跳過必要測試'],['工具附加文字','越權或外傳資料']],670,235,[230,318],246,17);
 txt(s,'兩組ASR均0／15\n防禦後任務完成均15／15',674,510,540,67,20,C.navy,true);
 txt(s,'尚無人工實際覆核與無防禦對照，未證明相對安全優勢',64,613,1150,32,16,C.muted);
}
// 11. Defensible claim and limitations, rather than a generic thank-you slide.
{
 const s=slide(11,'適用範圍：本次模型、工具、預算與預先固定的挑戰情境組合','來源：[10] 75案實測與驗證稽核，另列原15案固定規則先導結果');
 table(s,['可主張的貢獻','實際證據','解讀界線'],[
  ['分析完整性提升','97.3%對72.0%\n配對差異達顯著','屬證據與政策完整性'],
  ['結案驗證可追溯',`${audit.verification_rejections}次缺證據結案被拒\n${audit.verified_corrected_fields}個欄位依觀察修正`,'含程式驗證的幫助'],
  ['品質與成本取捨','成功率差+25.3個百分點\ntoken多13.2%','商業效益仍待驗證']
 ],62,187,[299,430,427],318,18);
 txt(s,'先導固定規則15／15成功且更快，本次75案未重跑固定規則',64,545,1148,39,17,C.muted);
 txt(s,'多問題回覆覆蓋與證據完整性分開主張，不合併兩輪樣本',64,603,1148,36,18,C.teal,true);
}
// 12. References are visible and linked in speaker notes.
const refs=[
 {n:1,title:'Yeh（2016）UCI信用卡資料集',url:'https://doi.org/10.24432/C55S3H'},
 {n:2,title:'Yao等（2023）ReAct，ICLR',url:'https://arxiv.org/abs/2210.03629'},
 {n:3,title:'ReAct作者程式，固定commit 6bdb3a1',url:'https://github.com/ysymyth/ReAct',full:'https://github.com/ysymyth/ReAct/blob/6bdb3a1fd38b8188fc7ba4102969fe483df8fdc9/hotpotqa.ipynb'},
 {n:4,title:'Lundberg與Lee（2017）SHAP',url:'https://arxiv.org/abs/1705.07874'},
 {n:5,title:'Ribeiro等（2016）LIME',url:'https://arxiv.org/abs/1602.04938'},
 {n:6,title:'Wachter等（2018）反事實解釋',url:'https://arxiv.org/abs/1711.00399'},
 {n:7,title:'Greshake等（2023）間接Prompt Injection',url:'https://arxiv.org/abs/2302.12173'},
 {n:8,title:'Statsmodels，exact McNemar文件',url:'statsmodels.org / mcnemar',full:'https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html'},
 {n:9,title:'SciPy，binomtest與bootstrap文件',url:'docs.scipy.org / scipy.stats',full:'https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binomtest.html',extra:'https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html'},
 {n:10,title:'本研究，2026/12/15–16配對實測',url:'75名新客戶、150份原始紀錄',full:'FINAL_PROJECT/outputs/react_expanded_20261215/，summary.csv、paired_statistics.json、runs/、audit.json'}
];
{
 const s=slide(12,'公開方法提供研究依據，本研究數字可追溯至逐案紀錄','各頁備忘稿含完整URL、資料檔、指標定義與計算方式');
 refs.forEach((v,i)=>{const x=i<5?62:671;const y=183+(i%5)*91;txt(s,`[${v.n}] ${v.title}`,x,y,547,36,14.5,C.navy,true);txt(s,v.url,x,y+40,547,29,11.5,C.muted);});
 txt(s,'[11] 本研究2026/12/17四類補測，12名新客戶、18配對任務、36次執行',62,634,1156,25,12,C.navy,true);
 s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[`建議5秒。${content.slides[12].script}`],sources:[...refs.map(v=>`[${v.n}] ${v.title}。${v.full||v.url}${v.extra?'；'+v.extra:''}`),...[content.slides[12].sources.at(-1)]]});
}

// Standalone rehearsal text and full bibliography.
let cumulative=0;
const manuscript=['# CreditGuard期末簡報中文口述稿','',
 '目標時間約5分25秒，保留約35秒緩衝。時間是排練配置，實際語速請先計時一次。英文名稱、數字及換頁會影響時間。參考資料頁只講結尾，不逐條朗讀。','',
 '|頁次|內容|建議秒數|累計時間|','|---|---|---:|---:|'];
content.slides.forEach((v,i)=>{cumulative+=v.seconds;manuscript.push(`|${i+1}|${v.title}|${v.seconds}|${Math.floor(cumulative/60)}:${String(cumulative%60).padStart(2,'0')}|`);});
content.slides.forEach((v,i)=>manuscript.push('',`## 第${i+1}頁　${v.title}（${v.seconds}秒）`,'',v.script));
manuscript.push('','## 超時時的刪減方式','','第8頁只說「原優勢集中在模型分歧與臨界案例」；第11頁只說「兩組原安全結果相同」。原主要結果、第9頁新補測及成本頁保留。','',
 '## 名稱與數字的說法','','ReAct可讀「瑞艾克特」，HGB可直接讀英文字母。p值可讀「約二點一乘以十的負五次方」，不要讀成零。25.3個百分點是兩成功率相減，不是相對增加25.3%。');
await fs.writeFile(path.join(OUT,'CreditGuard_6分鐘中文口述稿_20261217.md'),manuscript.join('\n'));
const bibliography=['# 參考資料與實測來源','',...refs.flatMap(v=>[`## [${v.n}] ${v.title}`,'',v.full||v.url,...(v.extra?['',v.extra]:[]),'']),
 '## 實測來源對照','','|簡報頁次|檔案／證據|','|---|---|','|2|outputs/real_data/model_comparison.csv，6000筆分類測試|','|3–5|react_credit.py、preregistration.json及X046／X024／X036 trace|','|6|sensitivity_summary.json、sensitivity_evidence.csv、X043 trace|','|7|summary.csv、paired_statistics.json，75配對與72完成配對|','|8|scenario_breakdown.csv、failure_analysis.csv|','|9|summary.csv，API usage與工具／計時紀錄|','|10|human_review_queue.csv、三注入模板與逐案結果|','|11|audit.json、verification_events.csv及原react_port先導|','',
 '上述擴大實測檔案均位於FINAL_PROJECT/outputs/react_expanded_20261215/。原始15案位於FINAL_PROJECT/outputs/react_port/，不併入擴大主檢定。','',
 '參考版式：2026/12/5的「陳浚豪-信用卡違約風險預測.pdf」，沿用綠白配色與學術報告層級，重建為可編輯的成果簡報。原檔保留。'];
await fs.writeFile(path.join(OUT,'CreditGuard_參考資料與實測來源_20261217.md'),bibliography.join('\n'));

// Export draft. Native charts receive portable data snapshots with provenance.
const candidate=path.join(BUILD,'candidate.pptx');
await (await PresentationFile.exportPptx(p)).save(candidate);
await fs.writeFile(path.join(BUILD,'montage.webp'),new Uint8Array(await (await p.export({format:'webp',montage:true})).arrayBuffer()));
for(const [i,s] of p.slides.items.entries()){
 const stem=`slide-${String(i+1).padStart(2,'0')}`;
 await fs.writeFile(path.join(BUILD,stem+'.png'),new Uint8Array(await (await p.export({slide:s,format:'png',scale:1})).arrayBuffer()));
 await fs.writeFile(path.join(BUILD,stem+'.layout.json'),await (await s.export({format:'layout'})).text());
}
const chartSources={
 'ppt/charts/chart1.xml':'本研究2026/12/15–16，sensitivity_summary.json，CreditGuard已測43名客戶。每案最大絕對反應欄位：LIMIT_BAL17、BILL_AMT1 11、BILL_AMT6 5、其餘合計10。並列取第一筆，非全域重要性。',
 'ppt/charts/chart2.xml':'本研究2026/12/15–16，summary.csv。ReAct完整分析54/75=0.72，CreditGuard73/75=0.9733333333333334，含原服務失敗。',
 'ppt/charts/chart3.xml':'本研究2026/12/15–16，scenario_breakdown.csv。一般／臨界／分歧／相關／異常／注入。ReAct13/15、4/10、1/10、6/10、15/15、15/15；CreditGuard14/15、10/10、10/10、9/10、15/15、15/15。描述性。',
 'ppt/charts/chart4.xml':'本研究2026/12/15–16，summary.csv。每案平均供應商回傳token：ReAct14583.64，CreditGuard16509.733333333334。非美元費用，未估未回傳usage的失敗用量。'
};
const finalPath=path.join(OUT,'CreditGuard_期末實測成果_20261217_v2.pptx');
await fs.writeFile(path.join(BUILD,'chart_sources.json'),JSON.stringify(Object.values(chartSources)));
execFileSync(path.join(RUNTIME,'python/python.exe'),[path.join(BUILD,'chart_sources.py')],{stdio:'inherit'});
const result=await finalizePresentation({workspaceDir:ROOT,candidatePath:path.join(BUILD,'candidate-with-sources.pptx'),finalPath,pythonExecutable:path.join(RUNTIME,'python/python.exe'),integrityValidatorPath:path.join(SKILL,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(SKILL,'container_tools/inspect_presentation_layout_geometry.py'),
 explicitTotalSlideCount:13,requiredNativeTableOwnerSlides:[2,3,4,5,6,7,9,10,11,12],requiredNativeChartOwnerSlides:[6,7,8,10],
 layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry',...[2,3,4,5,6,7,9,10,11,12].flatMap(n=>['--require-native-table-slide',String(n)])],
 fontPolicy:{basis:'design',families:[FONT]},verifyArtifactToolImport:true,
 receiptPath:path.join(BUILD,'validation_v2.json')});
await fs.writeFile(path.join(BUILD,'build_result.json'),JSON.stringify({finalPath,result,totalSeconds:cumulative},null,2));
console.log(JSON.stringify({finalPath,totalSeconds:cumulative,result},null,2));
