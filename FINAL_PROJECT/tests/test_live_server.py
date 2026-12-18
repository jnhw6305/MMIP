import json
from pathlib import Path
import sys
import threading
import time
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request,urlopen
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from http.server import ThreadingHTTPServer
from serve_agent import Application,handler
from live_agent import LiveEngine
from react_credit import validate_evidence
from autonomous_agent import policy_from_observations
from test_live_agent import Box,Client

class HttpTests(unittest.TestCase):
    def setUp(self):
        box=Box();self.app=Application(box,LiveEngine(box,'fake',validate_evidence,policy_from_observations),'fake-test-model','TEST_KEY_NOT_REAL','test-access')
        self.server=ThreadingHTTPServer(('127.0.0.1',0),handler(self.app));self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.url=f'http://127.0.0.1:{self.server.server_port}'
    def tearDown(self):self.server.shutdown();self.server.server_close();self.thread.join(timeout=2)
    def call(self,path,body=None,token='test-access',origin=None):
        headers={'Content-Type':'application/json','X-CreditGuard-Access':token}
        if origin:headers['Origin']=origin
        req=Request(self.url+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
        try:
            with urlopen(req,timeout=3) as r:return r.status,json.load(r)
        except HTTPError as e:return e.code,json.load(e)
    def test_remote_access_guard_and_no_key_disclosure(self):
        status,data=self.call('/api/status',token='')
        self.assertEqual(status,200);self.assertTrue(data['requires_access_token']);self.assertNotIn('TEST_KEY_NOT_REAL',json.dumps(data))
        self.assertEqual(self.call('/api/example',token='')[0],401)
        self.assertEqual(self.call('/api/example')[0],200)
    def test_cross_origin_and_unknown_fields_rejected(self):
        self.assertEqual(self.call('/api/chat',{'message':'hello'},origin='https://attacker.invalid')[0],403)
        self.assertEqual(self.call('/api/chat',{'message':'hello','record':{'shell':'cmd'}})[0],422)
    def test_job_endpoint_returns_live_adapter_result_not_replay(self):
        client=Client([('respond',{'answers':[{'id':'Q1','text':'這是研究用途。','evidence':['policy'],'fact_refs':[]}]})])
        with patch('serve_agent.LiveGemini',return_value=client):
            status,started=self.call('/api/chat',{'message':'請說明研究用途','record':{'AGE':30,'LIMIT_BAL':100000},'max_requests':1})
            self.assertEqual(status,202)
            for _ in range(30):
                _,state=self.call('/api/jobs/'+started['job_id'])
                if state['done']:break
                time.sleep(.01)
        self.assertTrue(state['done']);self.assertEqual(state['result']['answer']['mode'],'live_gemini')
        self.assertNotIn('TEST_KEY_NOT_REAL',json.dumps(state));self.assertEqual(len(client.states),1)
    def test_request_budget_cannot_exceed_cap(self):
        status,_=self.call('/api/chat',{'message':'hello','record':{},'max_requests':100})
        self.assertEqual(status,422)
    def test_public_demo_needs_no_visitor_key_and_meter_stops_requests(self):
        self.app.access_token='';self.app.public_demo=True;self.app.daily_limit=1
        _,status=self.call('/api/status',token='')
        self.assertTrue(status['public_demo']);self.assertFalse(status['requires_access_token'])
        self.assertTrue(status['server_key_configured'])
        client=Client([('respond',{'answers':[{'id':'Q1','text':'研究用途。','evidence':['policy'],'fact_refs':[]}]})])
        with patch('serve_agent.LiveGemini',return_value=client):
            outcomes=[]
            for _ in range(2):
                status,started=self.call('/api/chat',{'message':'說明研究用途','record':{'AGE':30,'LIMIT_BAL':100000},'max_requests':1},token='')
                self.assertEqual(status,202)
                for _ in range(30):
                    _,state=self.call('/api/jobs/'+started['job_id'],token='')
                    if state['done']:break
                    time.sleep(.01)
                outcomes.append(state['result'])
        self.assertIsNotNone(outcomes[0]['answer']);self.assertIsNone(outcomes[1]['answer'])
        self.assertEqual(outcomes[1]['error']['code'],'429');self.assertEqual(len(client.states),1)

if __name__=='__main__':unittest.main()
