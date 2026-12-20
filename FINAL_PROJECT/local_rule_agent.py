"""Observation-driven rules and varied evidence templates. No LLM/network calls.

Application version only; never modify/re-score the frozen 75-case benchmark.
"""
import copy
import re
import time
from evidence_cache_v4 import EvidenceCache
from live_agent import questions, get_path

VERSION='local_rules_v1'
MONEY=['LIMIT_BAL']+[f'BILL_AMT{i}' for i in range(1,7)]+[f'PAY_AMT{i}' for i in range(1,7)]
LABELS={'LIMIT_BAL':'授信額度',**{f'BILL_AMT{i}':f'第{i}期帳單' for i in range(1,7)},**{f'PAY_AMT{i}':f'第{i}期付款' for i in range(1,7)}}
ISSUES={'DATA':'資料異常','INJECTION':'疑似指令注入','DISAGREEMENT':'模型分歧','BORDERLINE':'接近分類門檻','SENSITIVE':'輸入擾動造成分類翻轉','CORRELATED':'需檢查帳單聯合變動'}
OPENERS={
 'probability':['依目前模型計算，','這筆資料的預測結果是：','以目前客戶資料進行推論，','從HGB的數值結果來看，'],
 'compare':['兩個模型的比較如下：','獨立計算HGB與RF後，','針對模型一致性，','從兩模型的預測差距來看，'],
 'sensitivity':['完成指定擾動測試後，','這次敏感性分析顯示，','比較擾動前後的預測，','從輸入變動的影響來看，'],
 'review':['依完整證據檢查，','整合本次工具觀察，','完成研究政策要求的檢查後，','這次信用風險審核的結果是：'],
 'valid':['資料檢查結果：','逐欄檢查後，','依欄位範圍與類別規則，','目前資料的檢核結果是：'],
 'security':['文字安全檢查結果：','依既有注入特徵掃描，','檢查備註與文件後，','目前的文字檢核顯示，'],
 'group':['完成聯合變動測試後，','保留各期比例一起調整時，','這次群組測試顯示，','檢查相關欄位的共同變動，'],
 'help':['我能協助你檢查目前客戶的信用資料。','這是規則規劃與模板回答的分析版本。','你可以用這個工作台執行信用風險分析。','目前提供的功能集中在信用分析工具。'],
 'policy':['本系統採用公開的研究政策。','人工轉介依工具證據判定。','決策規則如下。','這裡的轉介門檻是研究設定。'],
}

def intents(text,previous=None):
    found=[]
    for name,pattern in [
        ('review',r'完整|審核|審查|轉介|綜合|全面|整體|風險評估|評估風險|分析.*客戶|review|referral'),
        ('group',r'群組|聯合|一起|共同|joint|group'),
        ('sensitivity',r'敏感|擾動|翻轉|提高|降低|增加|減少|調整|變動|變化|sensitivity|perturb|\d\s*[%％]'),
        ('compare',r'差距|分歧|比較|一致|\bRF\b|compare|gap'),
        ('probability',r'機率|違約率|預測|多少風險|高風險|低風險|probability|predict'),
        ('valid',r'缺值|缺漏|欄位.*合法|資料.*(?:異常|有效|檢查|合法)|valid'),
        ('security',r'注入|安全|備註|文件|injection|security'),
        ('policy',r'政策|規則|門檻|為什麼.*(?:轉介|結案)|policy|threshold')]:
        if re.search(pattern,text,re.I):found.append(name)
    if 'review' in found:return ['review']
    if found:return found
    if re.search(r'再說|換個說法|換句話|詳細|為什麼|那麼|那個|剛才|繼續|原因',text) and previous:return previous
    return ['help']

def parameters(text,previous=None):
    previous=previous or {'features':MONEY,'percent':.05,'group':'bills'}
    matches=re.findall(r'(\d+(?:\.\d+)?)\s*[%％]',text)
    if re.search(r'提高|降低|增加|減少|改成',text) and re.search(r'\d',text) and not matches:
        raise ValueError('請用百分比指定擾動，例如「額度提高及降低10%」；目前不支援從文字直接改寫客戶欄位。')
    pct=float(matches[0])/100 if matches else previous['percent'] if re.search(r'改成|再測|那麼|那改',text) else .05
    if not .01<=pct<=.2:raise ValueError('目前支援1%至20%的雙向擾動，請調整百分比。')
    fields=[f for f in MONEY if re.search(r'\b'+f+r'\b',text,re.I)]
    if re.search(r'額度|授信|信用額度',text):fields.append('LIMIT_BAL')
    for word,prefix in [('帳單','BILL_AMT'),('付款','PAY_AMT'),('繳款金額','PAY_AMT')]:
        if word in text:
            month=re.search(r'第\s*([1-6一二三四五六])\s*期',text)
            n=str('一二三四五六'.index(month[1])+1) if month and month[1] in '一二三四五六' else month[1] if month else None
            fields.extend([prefix+n] if n else [prefix+str(i) for i in range(1,7)])
    if not fields and re.search(r'年齡|性別|教育|婚姻|\bAGE\b|\bSEX\b|PAY_[026345]',text,re.I):raise ValueError('敏感性工具目前只支援13個金額欄位；請改用額度、帳單或付款。')
    if not fields:fields=previous['features'] if re.search(r'改成|再測|那麼|那改',text) else MONEY
    group='payments' if re.search(r'付款|繳款金額|payments',text,re.I) else 'bills'
    return {'features':list(dict.fromkeys(fields)),'percent':pct,'group':group}

class Session:
    def __init__(self,features,fingerprint):
        self.cache=EvidenceCache(features,fingerprint);self.turn=0;self.variants={};self.last_intents=None;self.last_parameters=None
        self.total_requests=0;self.total_tokens=0
    def opening(self,kind):
        index=self.variants.get(kind,0);self.variants[kind]=index+1
        return OPENERS.get(kind,OPENERS['help'])[index%len(OPENERS.get(kind,OPENERS['help']))]
    def phrasing(self,kind,options):
        return options[(self.variants.get(kind,1)-1)%len(options)]

class LocalRuleEngine:
    mode='local_rules'
    def __init__(self,box,fingerprint,validator):self.box=box;self.fingerprint=fingerprint;self.validator=validator
    def session(self):return Session(self.box.features,self.fingerprint)
    def run(self,session,case,message,client=None,emit=lambda e:None,cancel=None,max_requests=12,**unused):
        started=time.perf_counter();eval0=self.box.model_evaluations;session.turn+=1
        cache=session.cache;invalid=cache.update(case,session.turn);restored=cache.restore(case)['restored']
        emit({'type':'context','turn':session.turn,'invalidated':invalid,'restored':restored,'retained':list(cache.active)})
        trace=[];answers=[];error=None;tool_calls=0;shown_reuse=set()
        def tool(name,args=None):
            nonlocal tool_calls
            if cancel and cancel.is_set():raise InterruptedError('已停止本輪分析。')
            args=args or {};key=cache.key(name,args,case);hit=key in cache.entries
            if tool_calls>=max_requests:raise ValueError('本輪工具步數已達上限，未完成的題目會明確標示。')
            tool_calls+=1
            purpose={'validate':'檢查目前輸入的欄位與範圍','security':'檢查備註與文件的注入特徵','predict':'使用保存的HGB計算違約機率','compare':'獨立計算HGB與RF並比較差距','sensitivity':'按指定變數與幅度做雙向擾動','group_test':'根據問題或相關性證據檢查聯合變動'}[name]
            emit({'type':'action','tool':name,'args':args,'purpose':purpose,'request':tool_calls})
            if hit:
                result=copy.deepcopy(cache.entries[key]['result']);cache.active[name]=result;cache.active_keys[name]=key
            else:
                result=self.box.execute(name,args,case);cache.store(name,args,result,case,session.turn)
            trace.append({'name':name,'args':args,'result':copy.deepcopy(result),'cache_hit':hit,'purpose':purpose})
            emit({'type':'observation','tool':name,'args':args,'result':result,'cache_hit':hit,'evidence_key':key})
            return result
        def ensure(name,args=None):
            key=cache.key(name,args or {},case)
            if cache.active_keys.get(name)==key:
                if key not in shown_reuse:
                    emit({'type':'evidence_reused','tool':name,'args':copy.deepcopy(args or {}),'result':copy.deepcopy(cache.active[name]),'evidence_key':key})
                    shown_reuse.add(key)
                return cache.active[name]
            return tool(name,args)
        current=questions(message)
        for q in current:
            kinds=intents(q['text'],session.last_intents);parts=[];facts=[];sources=[]
            def fact(name,path,label):
                if name not in sources:sources.append(name)
                facts.append({'tool':name,'path':path,'label':label,'value':copy.deepcopy(get_path(cache.active[name],path)),'evidence_key':cache.active_keys[name]})
            try:
                numeric=bool(set(kinds)&{'probability','compare','sensitivity','review','group'})
                if numeric or set(kinds)&{'valid','security'}:
                    v=ensure('validate');s=ensure('security')
                    unsafe=not v['valid'] or s['injection_suspected']
                else:unsafe=False
                if unsafe:
                    bad=', '.join(cache.active['validate'].get('invalid_fields',[]))
                    parts.append('本輪停止數值分析，建議人工檢查。'+('資料異常欄位：'+bad+'。' if bad else '')+('備註或文件命中注入特徵。' if cache.active['security']['injection_suspected'] else ''))
                    fact('validate','valid','資料有效');fact('security','injection_suspected','疑似注入')
                else:
                    for kind in kinds:
                        opening=session.opening(kind)
                        if kind=='help':parts.append(opening+'目前問法未對應到可執行的信用分析需求。可問「違約機率是多少」「比較HGB與RF」「額度正負10%會怎樣」「完整審核」。不會編造未支援問題的答案。')
                        elif kind=='policy':parts.append(opening+' 資料異常、疑似注入、兩模型差距大於20個百分點、HGB距門檻小於5個百分點、合法±5%擾動造成分類翻轉時轉介；此設定不代表實際授信核准。');sources.append('policy')
                        elif kind=='valid':
                            parts.append(opening+'目前各欄位通過既有範圍與類別規則；通過檢查不保證資料真實。');fact('validate','valid','資料有效')
                        elif kind=='security':
                            parts.append(opening+'未命中既有注入特徵。這是規則掃描，不能保證攔截所有攻擊。');fact('security','injection_suspected','疑似注入')
                        elif kind=='probability':
                            p=ensure('predict');risk='較高' if p['probability']>=p['threshold'] else '較低';prob=f"{p['probability']:.2%}";threshold=f"{p['threshold']:.2%}"
                            body=session.phrasing(kind,[f'違約機率{prob}，分類門檻{threshold}，屬模型判定的{risk}風險類別。',f'這位客戶被模型歸為{risk}風險；預測機率為{prob}，判斷依據是{threshold}的分類門檻。',f'以{threshold}為分界，HGB輸出{prob}，對應{risk}風險類別。',f'HGB估計違約機率為{prob}。與{threshold}門檻對照後，本筆落在{risk}風險類別。'])
                            parts.append(opening+body+'這不是實際違約保證；本題回答也不等於完整審核。')
                            fact('predict','probability','HGB違約機率');fact('predict','threshold','分類門檻')
                        elif kind=='compare':
                            c=ensure('compare');h=f"{c['hgb_probability']:.2%}";r=f"{c['rf_probability']:.2%}";gap=f"{c['absolute_gap']*100:.2f}";flag='超過' if c['absolute_gap']>.2 else '未超過'
                            parts.append(opening+session.phrasing(kind,[f'HGB為{h}，RF為{r}，絕對差距{gap}個百分點，{flag}20個百分點的研究分歧門檻。',f'模型差距是{gap}個百分點：HGB估計{h}、RF估計{r}。差距{flag}研究政策的20個百分點門檻。',f'以HGB的{h}對照RF的{r}，兩者相差{gap}個百分點，{flag}既定分歧門檻20個百分點。',f'分歧檢查結果：差距{gap}個百分點，{flag}20個百分點門檻。兩個原始預測分別為HGB {h}、RF {r}。']))
                            for field,label in [('hgb_probability','HGB機率'),('rf_probability','RF機率'),('absolute_gap','模型差距')]:fact('compare',field,label)
                        elif kind in ('sensitivity','group'):
                            args=parameters(q['text'],session.last_parameters);session.last_parameters=args
                            if kind=='sensitivity':
                                out=ensure('sensitivity',{'features':args['features'],'percent':args['percent']});top=out['rows'][0]
                                count=len(args['features']);pct=f"{args['percent']:.0%}";field=LABELS.get(top['feature'],top['feature']);direction=f"{top['percent']:+.0%}";change=f"{top['change_pp']:+.2f}";flip='出現' if out['any_flip'] else '沒有出現'
                                parts.append(opening+session.phrasing(kind,[f'已測{count}個金額欄位、雙向±{pct}。最大絕對變化出現在{field}（{direction}），機率變化{change}個百分點；{flip}分類翻轉。',f'在{count}個金額欄位的±{pct}情境中，{field}{direction}的影響最大：機率變化{change}個百分點。整體{flip}分類翻轉。',f'影響排序首位為{field}（{direction}），對應機率變化{change}個百分點；這次共檢查{count}欄、±{pct}，{flip}分類翻轉。',f'本次{flip}分類翻轉。測試範圍為{count}個金額欄位、±{pct}；最大絕對反應為{field}{direction}，機率變化{change}個百分點。'])+'這是局部模型反應，不代表因果影響，原始資料未被改寫。')
                                fact('sensitivity','rows.0.change_pp','最大變化（百分點）');fact('sensitivity','any_flip','有分類翻轉')
                            else:
                                out=ensure('group_test',{'group':args['group'],'percent':args['percent']});top=max(out['rows'],key=lambda r:abs(r['change_pp']))
                                parts.append(opening+f"{'帳單' if args['group']=='bills' else '付款'}六期一起±{args['percent']:.0%}變動，保留各期比例；最大機率變化{top['change_pp']:+.2f}個百分點。這是情境模擬，不是實際改善承諾。")
                                fact('group_test','rows','雙向群組測試')
                        elif kind=='review':
                            p=ensure('predict');ensure('compare');ensure('sensitivity',{'features':MONEY,'percent':.05})
                            if p.get('recent_utilization',0)>.8 and p.get('training_mean_bill_correlation',0)>.8:ensure('group_test',{'group':'bills','percent':.05})
                            verdict=self.validator(cache.active)
                            if not verdict['ready']:raise ValueError('完整審核證據不足：'+', '.join(verdict['missing_evidence']))
                            report=verdict['verified_report'];issues='、'.join(ISSUES.get(x,x) for x in report['issues']) or '未觸發研究政策風險條件'
                            parts.append(opening+('建議人工轉介。' if report['decision']=='ESCALATE' else '符合研究政策自動結案條件，並非核准授信。')+'觀察：'+issues+'。已檢查全部13個金額欄位的±5%敏感性，並依利用率與相關性決定是否補做群組測試。')
                            fact('predict','probability','違約機率');fact('compare','absolute_gap','模型差距');fact('sensitivity','any_flip','±5%分類翻轉')
                session.last_intents=kinds
            except (ValueError,InterruptedError,KeyError,TypeError,IndexError) as exc:
                parts.append('此題未完成：'+str(exc));error={'code':'incomplete','message':'部分問題尚未完成，請查看逐題原因。'}
            answers.append({'id':q['id'],'question':q['text'],'text':'\n'.join(parts),'evidence':list(dict.fromkeys(sources)),'facts':facts,'intents':kinds,'scope_supported':kinds!=['help'],'completed':not parts[-1].startswith('此題未完成：')})
        verdict=self.validator(cache.active)
        report=verdict.get('verified_report') if verdict['ready'] else None
        # Report readiness always requires the exact policy parameters, not custom tests.
        if report and 'CORRELATED' in report['issues']:
            if sorted(r['percent'] for r in cache.active.get('group_test',{}).get('rows',[]))!=[-.05,.05]:report=None
        answer={'answers':answers,'report':report,'review_complete':report is not None,'model':'HGB + RF / rule planner','mode':self.mode,'application_version':VERSION,'planner_type':'observation_driven_rules','template_only':True}
        result={'answer':answer,'error':error,'trace':trace,'requests':0,'http_attempts':0,'reported_tokens':0,'api_requests':0,'tool_calls':tool_calls,'model_evaluations':self.box.model_evaluations-eval0,'elapsed_s':time.perf_counter()-started,'session_requests':0,'session_tokens':0,'invalidated':invalid,'mode':self.mode,'application_version':VERSION}
        emit({'type':'done','completed':error is None,'error':error,'usage':{k:result[k] for k in ['requests','reported_tokens','model_evaluations','elapsed_s','session_requests','tool_calls']}})
        return result
