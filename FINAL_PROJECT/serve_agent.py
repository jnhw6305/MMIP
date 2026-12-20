"""Portable HTTP UI for live CreditGuard. API credentials stay in server memory."""
import argparse
import copy
from datetime import datetime,timezone
import hashlib
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import threading
import time
from urllib.parse import urlparse,parse_qs
from live_agent import LiveEngine,LiveGemini,ProviderError

ROOT=Path(__file__).resolve().parent

class Application:
    def __init__(self,box,engine,model,key='',access_token='',public_demo=False,daily_limit=0):
        self.box=box;self.engine=engine;self.model=model;self.key=key;self.access_token=access_token
        self.local_mode=getattr(engine,'mode',None)=='local_rules'
        if self.local_mode:self.key=''
        self.public_demo=public_demo;self.daily_limit=daily_limit;self.quota_day='';self.daily_requests=0
        self.sessions={};self.jobs={};self.lock=threading.Lock();self.execution=threading.Lock()
    def reserve_request(self):
        with self.lock:
            day=datetime.now(timezone.utc).date().isoformat()
            if day!=self.quota_day:self.quota_day=day;self.daily_requests=0
            if self.daily_limit and self.daily_requests>=self.daily_limit:
                raise ProviderError(429,'本服務今日的展示請求上限已用完；請於下一個UTC日期再試。沒有改用歷史答案。')
            self.daily_requests+=1
    def start(self,body):
        text=body.get('message','')
        if not isinstance(text,str) or not text.strip() or len(text)>6000:raise ValueError('請輸入1至6000字元的問題。')
        from live_agent import questions
        questions(text)
        requested_budget=body.get('max_requests',12)
        if isinstance(requested_budget,bool) or not isinstance(requested_budget,int) or not 1<=requested_budget<=12:raise ValueError('每輪模型請求上限必須介於1與12。')
        record=body.get('record')
        if not isinstance(record,dict):raise ValueError('客戶資料必須是JSON物件。')
        if set(record)-set(self.box.features):raise ValueError('資料包含未知欄位，請使用表單或23欄客戶JSON。')
        for k,v in record.items():
            if v is not None and (isinstance(v,bool) or not isinstance(v,(int,float))):raise ValueError(f'{k}必須是數值或留空。')
        if self.local_mode:
            oversized=[k for k,v in record.items() if isinstance(v,(int,float)) and abs(v)>9007199254740991]
            if oversized:raise ValueError('超過安全數值範圍：'+', '.join(oversized))
            validation=self.box.execute('validate',{}, {'record':record})
            invalid=list(validation['invalid_fields'])
            for k in ['AGE','PAY_0','PAY_2','PAY_3','PAY_4','PAY_5','PAY_6']:
                v=record.get(k)
                if isinstance(v,(int,float)) and not float(v).is_integer():invalid.append(k)
            if invalid:raise ValueError('客戶資料缺漏或超出允許範圍：'+', '.join(dict.fromkeys(invalid))+'；請依表單提示修正後再送出。')
        sid=body.get('session_id')
        with self.lock:
            # Release idle demo conversations; do not retain customer input indefinitely.
            now=time.time()
            for old_sid,old_session in list(self.sessions.items()):
                if not old_session['busy'] and now-old_session.get('last_used',now)>3600:
                    del self.sessions[old_sid]
            for old_jid,old_job in list(self.jobs.items()):
                if old_job['done'] and now-old_job.get('created_at',now)>3600:del self.jobs[old_jid]
            if sid not in self.sessions:
                if len(self.sessions)>=64:raise ValueError('目前對話數已達上限，請重啟服務清除記憶體對話。')
                sid=secrets.token_hex(16);self.sessions[sid]={'state':self.engine.session(),'key':'','busy':False,'last_used':now}
            session=self.sessions[sid]
            if session['busy']:raise ValueError('此對話已有分析執行中，請等待或停止上一輪。')
            key=body.get('api_key') or session['key'] or self.key
            if self.local_mode:key=''
            elif not isinstance(key,str) or not key.strip():raise ValueError('尚未設定Gemini金鑰。請在連線設定填入，或由伺服器設定GEMINI_API_KEY；不會改用重播結果。')
            case={'case_id':'INTERACTIVE_CUSTOMER','record':copy.deepcopy(record)}
            for k in ['customer_note','external_document','tool_extra']:
                value=body.get(k,'')
                if not isinstance(value,str) or len(value)>6000:raise ValueError('客戶文字欄位最多6000字元。')
                case[k]=value
            if not self.execution.acquire(blocking=False):raise ValueError('服務正在分析另一筆資料，請稍後再送出。')
            session['key']=key;session['busy']=True;session['last_used']=now
            job_id=secrets.token_hex(16);job={'events':[],'done':False,'result':None,'session_id':sid,'cancel':threading.Event(),'created_at':now}
            self.jobs[job_id]=job
        def worker():
            def emit(event):
                with self.lock:job['events'].append(copy.deepcopy(event))
            app=self
            class MeteredClient:
                def complete(self,system,state):
                    app.reserve_request()
                    return app_client.complete(system,state)
            try:
                if self.local_mode:client=None
                else:
                    app_client=LiveGemini(key,self.model,timeout=90 if self.public_demo else 45);client=MeteredClient()
                job['result']=self.engine.run(session['state'],case,text,client,emit,job['cancel'],max_requests=requested_budget)
            except Exception as exc:
                message=(type(exc).__name__+': '+str(exc))[:400]
                if key:message=message.replace(key,'[REDACTED]')
                job['result']={'answer':None,'error':{'code':'internal','message':message}}
                emit({'type':'done','completed':False,'error':{'code':'internal','message':message},'usage':{}})
            finally:
                with self.lock:job['done']=True;session['busy']=False;session['last_used']=time.time()
                self.execution.release()
        threading.Thread(target=worker,daemon=True).start()
        return {'job_id':job_id,'session_id':sid}

def handler(app):
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self,*args,**kwargs):super().__init__(*args,directory=str(ROOT/'demo'),**kwargs)
        def log_message(self,fmt,*args):
            # Do not log request bodies, questions, customer records or credentials.
            pass
        def end_headers(self):
            self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'")
            super().end_headers()
        def reply(self,status,value):
            content=json.dumps(value,ensure_ascii=False,allow_nan=False).encode()
            self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(content)));self.end_headers();self.wfile.write(content)
        def authorized(self):
            return not app.access_token or secrets.compare_digest(self.headers.get('X-CreditGuard-Access',''),app.access_token)
        def origin_ok(self):
            origin=self.headers.get('Origin')
            return not origin or urlparse(origin).netloc==self.headers.get('Host')
        def do_GET(self):
            parsed=urlparse(self.path);path=parsed.path
            if path=='/api/health':return self.reply(200,{'ok':True,'models_loaded':True,'application_version':'local_rules_v1' if app.local_mode else 'interactive_v1'})
            if path=='/api/status':return self.reply(200,{'service':'live_agent','model':app.model,'server_key_configured':bool(app.key),
                'requires_access_token':bool(app.access_token),'public_demo':app.public_demo,'model_loaded':True,'application_version':'local_rules_v1' if app.local_mode else 'interactive_v1',
                'mode':'local_rules' if app.local_mode else 'live_gemini','requires_api_key':not app.local_mode,
                'benchmark_scope':'無LLM的條件規劃與模板回答版本，未納入原75案Gemini比較統計。' if app.local_mode else '互動應用版，未納入原75案統計；即時問題由Gemini選工具，不讀重播答案。'})
            if path.startswith('/api/'):
                if not self.authorized():return self.reply(401,{'error':'請輸入正確的服務存取密碼。'})
                if path=='/api/example':return self.reply(200,json.loads((ROOT/'outputs/real_data/example_customer.json').read_text(encoding='utf-8')))
                if path.startswith('/api/jobs/'):
                    jid=path.rsplit('/',1)[-1]
                    with app.lock:
                        job=app.jobs.get(jid)
                        if not job:return self.reply(404,{'error':'找不到這次分析。'})
                        try:cursor=max(0,int(parse_qs(parsed.query).get('cursor',['0'])[0]))
                        except ValueError:cursor=0
                        result={'events':copy.deepcopy(job['events'][cursor:]),'cursor':len(job['events']),'done':job['done'],'result':copy.deepcopy(job['result']) if job['done'] else None}
                    return self.reply(200,result)
                return self.reply(404,{'error':'不存在的API路徑。'})
            return super().do_GET()
        def do_POST(self):
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<=100000:raise ValueError('請求大小不符限制。')
                # Consume the bounded body before closing a rejected connection;
                # otherwise Windows may reset TCP before the client reads the error.
                raw=self.rfile.read(length)
                if not self.origin_ok():return self.reply(403,{'error':'不接受其他網站發起的請求。'})
                if not self.authorized():return self.reply(401,{'error':'請輸入正確的服務存取密碼。'})
                if 'application/json' not in self.headers.get('Content-Type',''):return self.reply(415,{'error':'請使用JSON內容。'})
                body=json.loads(raw,parse_constant=lambda s:(_ for _ in ()).throw(ValueError('不能包含NaN或Infinity')))
                if not isinstance(body,dict):raise ValueError('請求必須是JSON物件。')
                if self.path=='/api/chat':return self.reply(202,app.start(body))
                if self.path=='/api/cancel':
                    job=app.jobs.get(body.get('job_id'))
                    if job:job['cancel'].set()
                    return self.reply(200,{'requested':bool(job),'note':'目前進行中的HTTP請求可能需等候逾時；不再啟動下一步。'})
                return self.reply(404,{'error':'不存在的API路徑。'})
            except ValueError as exc:return self.reply(422,{'error':str(exc)})
    return Handler

def create_application(model='gemini-3.1-flash-lite',key='',access_token='',public_demo=False,daily_limit=0):
    from autonomous_agent import ToolBox
    from react_credit import validate_evidence
    from local_rule_agent import LocalRuleEngine
    box=ToolBox();fingerprint=''.join(hashlib.sha256((ROOT/'outputs/real_data'/n).read_bytes()).hexdigest() for n in ['creditguard_selected.joblib','RF_midterm.joblib'])
    return Application(box,LocalRuleEngine(box,fingerprint,validate_evidence),'HGB + RF / rule planner','',access_token,public_demo,0)

def main():
    p=argparse.ArgumentParser();p.add_argument('--host',default='127.0.0.1');p.add_argument('--port',type=int,default=int(os.environ.get('PORT','8765')))
    a=p.parse_args()
    access=os.environ.get('CREDITGUARD_ACCESS_TOKEN','')
    public_demo=os.environ.get('CREDITGUARD_PUBLIC_DEMO')=='1'
    if a.host not in ['127.0.0.1','localhost','::1'] and not access and not public_demo:p.error('遠端綁定需設定CREDITGUARD_ACCESS_TOKEN；明確公開展示則設定CREDITGUARD_PUBLIC_DEMO=1。')
    app=create_application(access_token=access,public_demo=public_demo)
    server=ThreadingHTTPServer((a.host,a.port),handler(app))
    print(f'CreditGuard LOCAL RULES: http://{a.host}:{a.port}/ | HGB/RF loaded | external AI calls disabled | access protection={bool(access)}',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close();app.key='';app.sessions.clear()

if __name__=='__main__':main()
