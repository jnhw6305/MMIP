const $=id=>document.getElementById(id);let sid=null,jobId=null,cursor=0,busy=false,lastResult=null,online=false;
const groups=[['基本資料',[['LIMIT_BAL','授信額度'],['AGE','年齡'],['SEX','性別代碼'],['EDUCATION','教育代碼'],['MARRIAGE','婚姻代碼']]],['六期繳款狀態',['PAY_0','PAY_2','PAY_3','PAY_4','PAY_5','PAY_6'].map((k,i)=>[k,`第${i+1}期 ${k}`])],['六期帳單金額',Array.from({length:6},(_,i)=>[`BILL_AMT${i+1}`,`第${i+1}期帳單`])],['六期付款金額',Array.from({length:6},(_,i)=>[`PAY_AMT${i+1}`,`第${i+1}期付款`])]];
function node(tag,text,cls){const el=document.createElement(tag);if(text!==undefined)el.textContent=text;if(cls)el.className=cls;return el;}
groups.forEach(([title,fields])=>{const f=node('fieldset');f.append(node('legend',title));const grid=node('div',undefined,'fields');fields.forEach(([key,label])=>{const box=node('div',undefined,'field'),id=`field-${key}`,l=node('label',label);l.htmlFor=id;const input=node('input');input.type='number';input.step='any';input.id=id;input.name=key;box.append(l,input);grid.append(box);});f.append(grid);$('record-form').append(f);});
function alertMessage(text,ok=false){$('service-message').hidden=false;$('service-message').textContent=text;$('service-message').className='service-message'+(ok?' ok':'');}
function accessHeaders(){return {'Content-Type':'application/json','X-CreditGuard-Access':$('access-token').value};}
async function api(path,body){const res=await fetch(path,body===undefined?{headers:accessHeaders()}:{method:'POST',headers:accessHeaders(),body:JSON.stringify(body)});let value;try{value=await res.json();}catch{throw Error('後端沒有回傳JSON；請用serve_agent.py啟動此網頁。');}if(!res.ok)throw Error(value.error||`HTTP${res.status}`);return value;}
function populate(data){const record=data.record||data;groups.flatMap(g=>g[1]).forEach(([key])=>{$(`field-${key}`).value=record[key]??'';});$('customer-note').value=data.customer_note||'';$('external-document').value=data.external_document||'';}
// Synthetic demo inputs only: this does not query Gemini or sample real customers.
function randomExample(){
 const integer=(lo,hi)=>lo+Math.floor(Math.random()*(hi-lo+1));
 const choose=values=>values[integer(0,values.length-1)];
 const profile=choose(['regular','occasional','repeated']);
 const record={LIMIT_BAL:choose([30000,50000,80000,100000,150000,200000,300000,500000]),AGE:integer(22,70),SEX:choose([1,2]),EDUCATION:choose([1,2,3]),MARRIAGE:choose([1,2,3])};
 // Avoid an identical visible headline pair on consecutive loads.
 if(record.LIMIT_BAL===Number($('field-LIMIT_BAL').value)&&record.AGE===Number($('field-AGE').value))record.AGE=record.AGE===70?22:record.AGE+1;
 let balance=Math.round(record.LIMIT_BAL*(profile==='regular'?.05+Math.random()*.45:.45+Math.random()*.45));
 const payKeys=['PAY_0','PAY_2','PAY_3','PAY_4','PAY_5','PAY_6'];
 for(let i=5;i>=0;i--){
  const status=profile==='regular'?0:profile==='occasional'?choose([0,0,0,1,2]):choose([0,1,2,2,3]);
  const payment=status===0?Math.round(balance*(.12+Math.random()*.6)):status===1?Math.round(balance*Math.random()*.05):0;
  const purchases=Math.round(record.LIMIT_BAL*(.01+Math.random()*.12));
  balance=Math.max(0,Math.min(Math.round(record.LIMIT_BAL*1.1),balance-payment+purchases));
  record[payKeys[i]]=status;record[`BILL_AMT${i+1}`]=balance;record[`PAY_AMT${i+1}`]=payment;
 }
 return {record,customer_note:'',external_document:''};
}
async function checkConnection(load=false){if(location.protocol==='file:'){online=false;$('connection').textContent='尚未啟動後端';alertMessage('這是即時Agent介面，需要Python服務。請在FINAL_PROJECT執行 python serve_agent.py，再開啟 http://127.0.0.1:8765/ 。此頁不會以舊答案替代連線。');return;}
 try{const status=await api('/api/status');online=true;$('connection').textContent=status.mode==='local_rules'?'本機模型已載入・外部AI請求0次':'服務版本與此介面不符';$('connection').classList.add('ready');$('access-setting').hidden=!status.requires_access_token;
 if(status.requires_access_token&&!$('access-token').value)alertMessage('這是遠端服務，請先在右側填入服務存取密碼，再按檢查連線。');
 else{if(load){await api('/api/example');populate(randomExample());}alertMessage('已連接無API分析後端：使用HGB、RF與條件規劃，多樣化模板組合真實工具證據。沒有語言模型，不消耗Gemini額度。',true);}
 }catch(e){online=false;$('connection').textContent='後端尚未連接';alertMessage(e.message);}}
function setBusy(value){busy=value;['send','audit','upload','load-example','new-session'].forEach(id=>$(id).disabled=value);document.querySelectorAll('#record-form input').forEach(e=>e.disabled=value);$('stop').disabled=!value;}
function message(role,text,cls=''){const el=node('article',undefined,`message ${role} ${cls}`);el.append(node('span',role==='user'?'你':'CreditGuard','tag'),node('div',text));$('messages').append(el);$('messages').scrollTop=$('messages').scrollHeight;return el;}
function eventCard(title,body,cls=''){const el=node('div',undefined,'event '+cls);el.append(node('b',title));if(body)el.append(node('div',body,'purpose'));$('trace').append(el);return el;}
function metric(label,value){const row=node('div');row.append(node('dt',label),node('dd',String(value)));$('usage').append(row);}
function toolParameterText(args){return args&&typeof args==='object'&&!Array.isArray(args)&&Object.keys(args).length===0?'使用目前客戶資料，無額外設定':JSON.stringify(args,null,2);}
function event(e){if(e.type==='thinking')$('progress').textContent='正在依有效證據規劃工具…';
 if(e.type==='context'){const parts=[];if(e.invalidated.length)parts.push('失效：'+e.invalidated.join('、'));if(e.restored.length)parts.push('恢復快取：'+e.restored.join('、'));if(e.retained.length)parts.push('有效證據：'+e.retained.join('、'));eventCard('本輪資料與記憶',parts.join('；')||'新客戶，尚無工具證據','cache');}
 if(e.type==='action'){const card=eventCard(`${e.request}. 規則規劃器選擇 ${e.tool}`,e.purpose);const d=node('details');d.append(node('summary','工具參數'),node('pre',toolParameterText(e.args)));card.append(d);}
 if(e.type==='observation'){const card=eventCard(`${e.tool} 執行完成`,e.cache_hit?'重用與目前資料、參數及模型相符的快取':'已實際執行本機模型或檢查工具',e.cache_hit?'cache':'');const d=node('details');d.append(node('summary','查看真實工具結果'),node('pre',JSON.stringify(e.result,null,2)));card.append(d);}
 if(e.type==='rejected')eventCard('驗證退回，要求Agent補充',e.message,'error');
 if(e.type==='error')eventCard('服務中斷',e.message,'error');
 if(e.type==='done'){$('usage').replaceChildren();const u=e.usage||{};metric('外部AI請求',u.requests??0);metric('本輪工具呼叫',u.tool_calls??0);metric('本輪模型評估',u.model_evaluations??'—');metric('執行時間（秒）',Number(u.elapsed_s??0).toFixed(3));$('progress').textContent=e.completed?'本輪已完成，可繼續追問':'部分題目未完成，請查看逐題說明';}}
function factValue(f){if(typeof f.value==='boolean')return f.value?'是':'否';if(typeof f.value==='number'){if(/absolute_gap|borderline_distance|disagreement_threshold/.test(f.path))return (f.value*100).toFixed(2)+' 個百分點';if(/probability|threshold|perturbation/.test(f.path))return (f.value*100).toFixed(2)+'%';return Number.isInteger(f.value)?f.value.toLocaleString():f.value.toFixed(4);}return typeof f.value==='object'?JSON.stringify(f.value):String(f.value);}
function showResult(result){lastResult=result;$('export').disabled=false;const answer=result.answer;
 if(answer){const el=message('assistant','');el.lastChild.remove();for(const a of answer.answers){el.append(node('div',`${a.id}　${a.question}`,'answer-heading'),node('div',a.text));for(const f of a.facts){const card=node('div',f.label,'fact');card.append(node('b',factValue(f)),node('small',`證據：${f.tool}.${f.path}`));el.append(card);}el.append(node('div','引用：'+(a.evidence.join('、')||'本輪文字說明，未引用數值工具'),'citations'));}
 const report=answer.report;if(report){$('review-status').textContent=report.decision==='ESCALATE'?'完整審核：人工轉介':'完整審核：依研究政策自動結案';$('review-status').className='review-status '+(report.decision==='ESCALATE'?'escalate':'complete');}else{$('review-status').textContent='本輪問題已回覆，完整審核尚未完成';$('review-status').className='review-status';}}
 else{message('assistant',result.error?.message||'本輪未完成。已取得的工具證據會保留，沒有使用歷史答案替代。','error');$('review-status').textContent='未完成，不能當作審核通過';$('review-status').className='review-status';}
 $('messages').scrollTop=$('messages').scrollHeight;}
async function send(text){if(busy)return;if(!online){await checkConnection();if(!online)return;}text=text.trim();if(!text){alertMessage('請先輸入問題。');return;}const record={};groups.flatMap(g=>g[1]).forEach(([key])=>{const v=$(`field-${key}`).value;record[key]=v===''?null:Number(v);});
 message('user',text);$('question').value='';$('trace').replaceChildren();$('usage').replaceChildren();setBusy(true);$('progress').textContent='正在提交本輪問題…';
 try{const start=await api('/api/chat',{session_id:sid,message:text,record,customer_note:$('customer-note').value,external_document:$('external-document').value});sid=start.session_id;jobId=start.job_id;cursor=0;
 while(true){await new Promise(r=>setTimeout(r,650));const state=await api(`/api/jobs/${jobId}?cursor=${cursor}`);state.events.forEach(event);cursor=state.cursor;if(state.done){showResult(state.result);break;}}}
 catch(e){message('assistant',e.message,'error');$('progress').textContent='無法完成這次請求';}finally{setBusy(false);jobId=null;}}
$('send').onclick=()=>send($('question').value);$('audit').onclick=()=>send('請對目前這位客戶執行完整信用風險審核，說明模型預測、模型分歧、敏感輸入及是否需要人工轉介。');
$('question').onkeydown=e=>{if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)){e.preventDefault();send($('question').value);}};
document.querySelectorAll('[data-prompt]').forEach(b=>b.onclick=()=>{$('question').value=b.dataset.prompt;$('question').focus();});
$('connect').onclick=()=>checkConnection(true);$('load-example').onclick=()=>{populate(randomExample());$('file-name').textContent='隨機合成範例，可自行修改';alertMessage('已產生新的模擬客戶資料（非真實客戶，不耗用Gemini額度）。送出問題後才執行分析；同一對話會重新檢查舊證據。',true);};
$('upload').onchange=async e=>{const f=e.target.files[0];if(!f)return;try{if(f.size>100000)throw Error('JSON檔案過大。');populate(JSON.parse(await f.text()));$('file-name').textContent=f.name;alertMessage('已載入資料；送出問題後才會重新檢查並執行Agent。',true);}catch(err){alertMessage('無法載入JSON：'+err.message);}};
$('stop').onclick=async()=>{if(jobId){await api('/api/cancel',{job_id:jobId});$('progress').textContent='已要求停止；目前請求完成或逾時後不再啟動下一步。';}};
$('new-session').onclick=()=>{sid=null;lastResult=null;$('messages').replaceChildren();$('trace').replaceChildren();$('usage').replaceChildren();$('review-status').textContent='新對話，尚未審核';$('export').disabled=true;message('assistant','已開啟新對話，這次不沿用先前客戶的工具證據。');};
$('export').onclick=()=>{if(!lastResult)return;const url=URL.createObjectURL(new Blob([JSON.stringify(lastResult,null,2)],{type:'application/json'})),a=node('a');a.href=url;a.download='CreditGuard_live_analysis.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
checkConnection(true);
