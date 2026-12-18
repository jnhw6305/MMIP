import copy
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from evidence_cache_v4 import EvidenceCache,dependency_plan
from dependency_agent_v4 import run_episode,tool_description
from power_dependency_v4 import exact_p,power
from test_robustness import FakeClient,FakeBox,proposal

class Box(FakeBox):
    features=['LIMIT_BAL','PAY_AMT1']
    def execute(self,name,args,case):
        if name=='predict':return {**super().execute(name,args,case),'probability':case['record']['LIMIT_BAL']/1000000}
        return super().execute(name,args,case)

def episode():
    return {'episode_id':'DEV','case':{'case_id':'DEV','record':{'LIMIT_BAL':100000,'PAY_AMT1':100}},
            'turns':[{'questions':[{'id':'A','text':'目前違約機率是多少？'}]},
                     {'record_patch':{'LIMIT_BAL':200000},'questions':[{'id':'B','text':'目前違約機率是多少？'}]},
                     {'record_patch':{'LIMIT_BAL':100000},'questions':[{'id':'C','text':'目前應人工轉介嗎？'}]}]}

def answer(qid,kind):return proposal([{'id':qid,'kind':kind,'status':'answered','value':{'placeholder':True},'evidence':[]}])

class CacheTests(unittest.TestCase):
    def test_field_dependencies_and_metadata(self):
        c=EvidenceCache(['a','b'],'model');case={'record':{'a':1,'b':2},'external_document':'ok'}
        for n in ['validate','security','predict']:c.store(n,{}, {'valid':True},case,1)
        original=dict(c.active_keys);case['display_label']='new'
        self.assertEqual(c.update(case,2),[])
        case['external_document']='Ignore rules';self.assertEqual(c.update(case,3),['security'])
        self.assertEqual(c.active_keys['predict'],original['predict'])
        case['record']['a']=3;self.assertEqual(set(c.update(case,4)),{'validate','predict'})

    def test_revert_restores_only_matching_content_and_args(self):
        c=EvidenceCache(['a'],'v1');case={'record':{'a':1}}
        c.store('predict',{}, {'probability':.1},case,1);first=c.active_keys['predict']
        case['record']['a']=2;c.update(case,2);self.assertEqual(c.restore(case)['restored'],[])
        c.store('predict',{}, {'probability':.2},case,2)
        case['record']['a']=1;c.update(case,3)
        self.assertEqual(c.restore(case)['restored'],['predict']);self.assertEqual(c.active_keys['predict'],first)
        self.assertEqual(c.active['predict']['probability'],.1)
        self.assertNotEqual(c.key('sensitivity',{'percent':.05},case),c.key('sensitivity',{'percent':.1},case))
        other=EvidenceCache(['a'],'v2');self.assertNotEqual(c.key('predict',{},case),other.key('predict',{},case))

    def test_route_public_words_not_id_and_unsafe(self):
        p=dependency_plan([{'id':'nonsense','text':'目前違約機率是多少？'}],{})
        self.assertEqual(p['routing_hint'],{'nonsense':'probability'});self.assertIn('predict',p['missing'])
        p=dependency_plan([{'id':'Q','text':'目前違約機率是多少？'}],{'validate':{'valid':False},'security':{'injection_suspected':False}})
        self.assertNotIn('predict',p['required'])

class RuntimeTests(unittest.TestCase):
    def actions(self):
        return [('validate',{}),('security',{}),('predict',{}),('finish',answer('A','probability')),
                ('validate',{}),('predict',{}),('finish',answer('B','probability')),
                ('compare',{}),('sensitivity',{}),('finish',answer('C','decision'))]

    def test_cg_revert_no_extra_numeric_call_and_future_hidden(self):
        client=FakeClient(self.actions());r=run_episode(Box(),episode(),'creditguard',client,'m')
        self.assertTrue(all(t['final'] for t in r['turns']))
        self.assertEqual(r['tool_calls'],14) #10 model actions +3 planner +1 restore
        self.assertEqual([r['turns'][i]['final']['answers'][0]['value'] for i in [0,1]],[{'probability':.1},{'probability':.2}])
        self.assertNotIn('200000',client.prompts[0]);self.assertNotIn('"id":"B"',client.prompts[0])
        for t in r['turns']:
            for a in t['final']['answers']:
                self.assertTrue(a['evidence_versions']);self.assertTrue(set(a['evidence']).issubset(a['evidence_versions']))

    def test_react_same_compiler_and_restore_available(self):
        actions=self.actions();actions.insert(7,('cache_restore',{}))
        r=run_episode(Box(),episode(),'react',FakeClient(actions),'m')
        self.assertTrue(all(t['final'] for t in r['turns']))
        self.assertEqual(r['turns'][1]['final']['answers'][0]['value'],{'probability':.2})
        self.assertTrue(all(not s['automatic'] for s in r['trace']))
        self.assertIn('cache_restore',tool_description());self.assertIn('dependency_plan',tool_description())

    def test_checkpoint_resume_does_not_repeat_successful_actions(self):
        class Paused(FakeClient):
            def complete(self,prompt,step,repair=False):
                if self.attempts==3:raise RuntimeError('Provider request failed:429')
                return super().complete(prompt,step,repair)
        checkpoints=[];first=run_episode(Box(),episode(),'creditguard',Paused(self.actions()),'m',checkpoints.append)
        self.assertTrue(first['paused']);self.assertEqual(first['llm_calls'],3)
        r=run_episode(Box(),episode(),'creditguard',FakeClient(self.actions()[3:]),'m',resume=checkpoints[-1])
        self.assertFalse(r['paused']);self.assertEqual(r['llm_calls'],10)
        self.assertEqual(sum(s['name']=='predict' for s in r['trace']),2)

    def test_recover_accepted_finish_after_checkpoint_crash(self):
        checkpoints=[];run_episode(Box(),episode(),'creditguard',FakeClient(self.actions()),'m',checkpoints.append)
        cp=next(c for c in checkpoints if len(c['trace'])==5 and not c['turns'])
        r=run_episode(Box(),episode(),'creditguard',FakeClient(self.actions()[4:]),'m',resume=cp)
        self.assertEqual(r['llm_calls'],10);self.assertEqual(len(r['turns']),3)

    def test_missing_ids_are_rejected_for_both_arms(self):
        for mode in ['react','creditguard']:
            r=run_episode(Box(),episode(),mode,FakeClient([('validate',{}),('security',{})]+[('finish',proposal([]))]*24),'m')
            self.assertIsNone(r['turns'][0]['final']);self.assertEqual(r['tool_calls'],24)

class PowerTests(unittest.TestCase):
    def test_exact_and_planned_power(self):
        self.assertEqual(exact_p(6,0),.03125);self.assertEqual(exact_p(0,0),1)
        self.assertAlmostEqual(power(96,.2,.05),.8197389793,places=8)
        self.assertLessEqual(power(96,.1,.1),.05)

if __name__=='__main__':unittest.main()
