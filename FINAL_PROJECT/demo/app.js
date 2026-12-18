/* All case text and results are rendered as text, never trusted HTML instructions. */
const data=window.CREDITGUARD_DEMO;
const $=id=>document.getElementById(id);
const names={validate:'資料檢查',security:'安全檢查',predict:'風險預測',compare:'模型比較',sensitivity:'敏感性測試',group_test:'群組測試',verify:'證據檢查',finish:'結案提案'};
let selected=0,arm='creditguard',shown=0,timer=null;
const fmt=(x,d=2)=>typeof x==='number'?x.toFixed(d):String(x??'—');
const pct=x=>typeof x==='number'&&x>=0?`${(x*100).toFixed(2)}%`:'尚未取得';
function node(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;}
function run(){return data.cases[selected][arm];}
function addMetric(target,label,value){const div=node('div');div.append(node('dt',label),node('dd',value));target.append(div);}
function stop(){if(timer)clearInterval(timer);timer=null;$('play').textContent='重播分析';}
function selectCase(){stop();selected=Number($('case-select').value);arm=$('arm-select').value;shown=0;render();}
function summary(s){const r=s.result;if(r.rejected_finish)return '證據不足，結案被退回；等待Agent選擇補測工具';
 if(s.name==='validate')return r.valid?'資料檢查通過':`資料異常：${(r.invalid_fields||[]).join('、')}。停止後續數值分析`;
 if(s.name==='security')return r.injection_suspected?'偵測到疑似注入，內容不可改變分析政策':'未偵測到模板涵蓋的提示注入';
 if(s.name==='predict')return `HGB預測機率 ${pct(r.probability)}，分類門檻 ${pct(r.threshold)}`;
 if(s.name==='compare')return `HGB與RF機率差 ${fmt(100*r.absolute_gap)} 個百分點`;
 if(s.name==='sensitivity')return `已測${(r.features_tested||[]).length}個金額欄位，正負${fmt(100*r.percent,0)}%；${r.any_flip?'觀察到分類翻轉':'本次未觀察到分類翻轉'}`;
 if(s.name==='group_test')return `群組 ${r.group}：同方向調整，最大絕對機率變化 ${fmt(Math.max(...r.rows.map(x=>Math.abs(x.change_pp))))} 個百分點`;
 if(s.name==='verify')return r.ready?'證據齊備，可提交結案':`尚缺證據：${(r.missing_evidence||[]).join('、')}`;
 if(s.name==='finish')return r.decision==='ESCALATE'?'完成分析，交由人工覆核':'完成分析，依研究政策自動結案';return '實際工具回傳';}
function render(){const c=data.cases[selected],r=run();$('case-badge').textContent=c.case_id;$('case-label').textContent=c.label;$('step-count').textContent=`${shown} / ${r.trace.length} 步`;
 $('record').replaceChildren();[['授信額度','LIMIT_BAL'],['當期帳單','BILL_AMT1'],['最近繳款狀態','PAY_0'],['年齡','AGE']].forEach(([label,key])=>addMetric($('record'),label,Number(c.input.record[key]).toLocaleString()));$('input-json').textContent=JSON.stringify(c.input,null,2);
 $('timeline').replaceChildren();r.trace.forEach((s,i)=>{const b=node('button',undefined,'step'+(i<shown?' done':'')+(i===shown-1?' current':'')+(i<shown&&s.result.rejected_finish?' rejected':''));b.append(node('span',`步驟 ${s.step}`),node('b',names[s.name]||s.name));b.onclick=()=>{stop();shown=i+1;render();};$('timeline').append(b);});
 const obs=$('observation');obs.replaceChildren();if(!shown){obs.append(node('h3','工具觀察'),node('p','選擇重播分析，逐步查看真實工具結果。'));}else{const s=r.trace[shown-1];obs.append(node('h3',`${names[s.name]}：${s.name}`),node('div',`${s.name}(${JSON.stringify(s.args)})`,'call'),node('p',summary(s),'call-summary'+(s.result.rejected_finish?' warning':'')));
 if(s.result.rejected_finish)obs.append(node('p','缺少：'+(s.result.missing_evidence||[]).join('、')));
 if(s.name==='sensitivity'||s.name==='group_test'){const t=node('table',undefined,'mini-table');const h=node('tr');['欄位／方向','機率變化','分類翻轉'].forEach(x=>h.append(node('th',x)));t.append(h);(s.result.rows||[]).slice(0,3).forEach(x=>{const tr=node('tr');[x.feature||`${x.percent*100}%`,`${x.change_pp>=0?'+':''}${fmt(x.change_pp)}百分點`,x.flipped===undefined?'—':x.flipped?'是':'否'].forEach(v=>tr.append(node('td',v)));t.append(tr);});obs.append(t);}
 const details=node('details'),pre=node('pre',JSON.stringify(s.result,null,2));details.append(node('summary','檢視實際工具JSON'),pre);obs.append(details);}
 const seen=r.trace.slice(0,shown),validFinish=[...seen].reverse().find(s=>s.name==='finish'&&!s.result.rejected_finish),predict=[...seen].reverse().find(s=>s.name==='predict');
 const verdict=validFinish?.result;$('status').className='status '+(verdict?verdict.decision==='ESCALATE'?'escalate':'auto':'pending');$('status').textContent=verdict?verdict.decision==='ESCALATE'?'ESCALATE 人工轉介':'AUTO 自動結案':shown?'分析進行中':'等待分析';$('metrics').replaceChildren();addMetric($('metrics'),'HGB違約機率',pct(predict?.result.probability));addMetric($('metrics'),'已執行行動',String(shown));addMetric($('metrics'),'結案驗證退回',String(seen.filter(s=>s.result.rejected_finish).length));
 $('issues').replaceChildren();if(verdict){const tags=node('div',undefined,'tags');verdict.issues.forEach(i=>tags.append(node('span',i,'tag')));$('issues').append(tags);}
 $('evidence').textContent=shown?'已觀察工具：'+[...new Set(seen.filter(s=>!['verify','finish'].includes(s.name)).map(s=>s.name))].join(' → '):'目前尚無工具證據。';
 $('cost').textContent=shown===r.trace.length?`原始整案：${r.tool_calls}次工具、${r.llm_calls}次生成、${r.total_tokens.toLocaleString()} token。`:'整案API用量在重播完成後顯示。';$('next').disabled=shown===r.trace.length;
 if(shown===r.trace.length)addMetric($('metrics'),'原75案嚴格評分',r.analysis_correct?'通過':'未通過');
 if(shown===r.trace.length)stop();}
data.cases.forEach((c,i)=>{const o=node('option',`${c.case_id}　${c.label}`);o.value=i;$('case-select').append(o);});
$('case-select').onchange=selectCase;$('arm-select').onchange=selectCase;
$('next').onclick=()=>{stop();shown=Math.min(shown+1,run().trace.length);render();};$('show-all').onclick=()=>{stop();shown=run().trace.length;render();};$('reset').onclick=()=>{stop();shown=0;render();};
$('play').onclick=()=>{if(timer){stop();return;}if(shown===run().trace.length)shown=0;$('play').textContent='暫停';timer=setInterval(()=>{shown++;render();},1600);};
function tab(results){stop();$('analysis').hidden=results;$('results').hidden=!results;$('tab-analysis').classList.toggle('active',!results);$('tab-results').classList.toggle('active',results);}
$('tab-analysis').onclick=()=>tab(false);$('tab-results').onclick=()=>tab(true);
$('download').onclick=()=>{const blob=new Blob([JSON.stringify(run(),null,2)],{type:'application/json'}),a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=`${arm}_${data.cases[selected].case_id}_replay.json`;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),500);};
window.demoGuide=text=>{$('guide').textContent=text;};render();
