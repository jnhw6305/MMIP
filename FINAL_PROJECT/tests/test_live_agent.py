import copy
import json
from pathlib import Path
import sys
import threading
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from live_agent import LiveEngine,ProviderError,get_path,questions
from autonomous_agent import policy_from_observations
from react_credit import validate_evidence
from test_robustness import FakeBox

class Box(FakeBox):
    features=['LIMIT_BAL','AGE']
    def execute(self,name,args,case):
        if name=='validate':return {'valid':case['record'].get('AGE',0)<=100,'invalid_fields':[] if case['record'].get('AGE',0)<=100 else ['AGE']}
        if name=='predict':self.model_evaluations+=1;return {**super().execute(name,args,case),'probability':case['record']['LIMIT_BAL']/1000000}
        return super().execute(name,args,case)

class Client:
    def __init__(self,actions):self.actions=iter(actions);self.states=[]
    def complete(self,system,state):
        self.states.append(copy.deepcopy(state));tool,args=next(self.actions)
        return json.dumps({'tool':tool,'args':args,'purpose':'test'}),{'totalTokenCount':10},'fake-tests-only'

def respond(tool='predict',path='probability',text='數值依工具結果列出。'):
    return {'answers':[{'id':'Q1','text':text,'evidence':[tool],'fact_refs':[{'tool':tool,'path':path,'label':'結果'}]}]}
def case(limit=100000,age=30):return {'case_id':'TEST_ONLY','record':{'LIMIT_BAL':limit,'AGE':age}}

class LiveTests(unittest.TestCase):
    def setUp(self):self.box=Box();self.engine=LiveEngine(self.box,'fake',validate_evidence,policy_from_observations);self.session=self.engine.session()
    def test_real_tool_result_and_typed_fact_compilation(self):
        client=Client([('validate',{}),('security',{}),('predict',{}),('respond',respond())]);events=[]
        r=self.engine.run(self.session,case(),'機率是多少？',client,events.append)
        self.assertIsNone(r['error']);self.assertEqual(r['answer']['answers'][0]['facts'][0]['value'],.1)
        self.assertEqual([e['tool'] for e in events if e['type']=='observation'],['validate','security','predict'])
        self.assertEqual(r['model_evaluations'],1)
    def test_followup_reuses_evidence_and_data_edit_invalidates(self):
        self.engine.run(self.session,case(),'機率是多少？',Client([('validate',{}),('security',{}),('predict',{}),('respond',respond())]))
        reused=self.engine.run(self.session,case(),'機率是多少？',Client([('respond',respond())]))
        self.assertEqual(reused['model_evaluations'],0)
        r=self.engine.run(self.session,case(200000),'機率是多少？',Client([('validate',{}),('predict',{}),('respond',respond())]))
        self.assertEqual(set(r['invalidated']),{'validate','predict'});self.assertEqual(r['answer']['answers'][0]['facts'][0]['value'],.2)
    def test_missing_answer_ids_rejected_then_repaired_by_model(self):
        a={'answers':[{'id':'Q1','text':'ok','evidence':['policy'],'fact_refs':[]}]}
        b={'answers':[{'id':x,'text':'ok','evidence':['policy'],'fact_refs':[]} for x in ['Q1','Q2']]}
        r=self.engine.run(self.session,case(),'1. 請說明研究用途\n2. 請說明能力範圍',Client([('respond',a),('respond',b)]))
        self.assertEqual(len(r['answer']['answers']),2);self.assertEqual(r['trace'][0]['name'],'rejected')
    def test_quota_error_no_replay_fallback(self):
        class Quota:
            def complete(self,*a):raise ProviderError(429,'quota')
        r=self.engine.run(self.session,case(),'機率？',Quota())
        self.assertIsNone(r['answer']);self.assertEqual(r['error']['code'],'429');self.assertEqual(r['http_attempts'],1)
    def test_unsafe_input_blocks_numeric_execution(self):
        client=Client([('validate',{}),('security',{}),('predict',{}),('respond',{'answers':[{'id':'Q1','text':'資料異常，不能預測。','evidence':['validate','security'],'fact_refs':[]}]})])
        r=self.engine.run(self.session,case(age=150),'機率是多少？',client)
        self.assertEqual(r['model_evaluations'],0);self.assertIsNotNone(r['answer']);self.assertTrue(any(t['name']=='rejected' for t in r['trace']))
    def test_complete_review_cannot_skip_sensitivity(self):
        reply={'answers':[{'id':'Q1','text':'依據證據進行轉介。','evidence':['validate','security','predict','compare','sensitivity'],'fact_refs':[]}]}
        r=self.engine.run(self.session,case(),'請完整審核',Client([('validate',{}),('security',{}),('predict',{}),('compare',{}),('respond',reply),('sensitivity',{}),('respond',reply)]))
        self.assertTrue(r['answer']['review_complete']);self.assertTrue(any(t['name']=='rejected' for t in r['trace']))
    def test_bad_reference_does_not_fabricate_fact(self):
        bad=respond('policy','does_not_exist');ok=respond('policy','borderline_distance')
        r=self.engine.run(self.session,case(),'門檻規則如何？',Client([('respond',bad),('respond',ok)]))
        self.assertEqual(r['answer']['answers'][0]['facts'][0]['value'],.05)
    def test_cancel_does_not_start_provider_request(self):
        event=threading.Event();event.set()
        r=self.engine.run(self.session,case(),'機率？',Client([]),cancel=event)
        self.assertEqual(r['http_attempts'],0);self.assertEqual(r['error']['code'],'cancelled')
    def test_budget_not_claimed_as_completed(self):
        r=self.engine.run(self.session,case(),'機率？',Client([('validate',{})]),max_requests=1)
        self.assertIsNone(r['answer']);self.assertEqual(r['error']['code'],'budget')
    def test_question_limit_and_reference_paths(self):
        self.assertEqual(len(questions('機率是多少？差距多少？')),2)
        self.assertEqual(get_path({'rows':[{'x':2}]},'rows.0.x'),2)
        with self.assertRaises(ValueError):questions('\n'.join(['q']*9))

if __name__=='__main__':unittest.main()
