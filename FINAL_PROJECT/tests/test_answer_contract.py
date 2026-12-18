import copy
import unittest
from test_robustness import FakeBox,FakeClient,proposal,episode
from evidence_answer_agent import run_episode
from answer_contract import compile_answers
from react_credit import validate_evidence
from autonomous_agent import policy_from_observations,MONEY

def observed():
    box=FakeBox();obs={n:box.execute(n,{}, {}) for n in ['validate','security','predict','compare','sensitivity']}
    obs['group_test']={'group':'bills','rows':[{'percent':-.05,'change_pp':-1.2},{'percent':.05,'change_pp':1.5}]}
    return obs
def compile_one(a,obs):
    return compile_answers([a],[{'id':'Q1','text':'question'}],obs,policy_from_observations,validate_evidence)

class ContractTests(unittest.TestCase):
    def test_repairs_wrong_value_schema_and_citations_from_observations(self):
        a={'id':'Q1','kind':'group','status':'answered','value':{'max_abs_change_pp':999},'evidence':['predict']}
        before=copy.deepcopy(a);out,events,errors=compile_one(a,observed())
        self.assertFalse(errors);self.assertEqual(a,before)
        self.assertEqual(out[0]['value'],{'group':'bills','max_abs_change_pp':1.5})
        self.assertEqual(out[0]['evidence'],['group_test']);self.assertTrue(events[0]['changed'])
    def test_no_observed_tool_means_no_fabricated_value(self):
        a={'id':'Q1','kind':'probability','status':'answered','value':{'probability':999},'evidence':[]}
        out,events,errors=compile_one(a,{});self.assertTrue(errors);self.assertFalse(events);self.assertEqual(out,[a])
    def test_unsafe_numeric_answer_requires_both_checks(self):
        obs=observed();obs['validate']={'valid':False}
        a={'id':'Q1','kind':'probability','status':'answered','value':{'probability':.1},'evidence':[]}
        out,events,errors=compile_one(a,obs)
        self.assertFalse(errors);self.assertEqual(out[0]['status'],'blocked');self.assertEqual(out[0]['value'],{'reason':'unsafe_input'})
        self.assertEqual(out[0]['evidence'],['validate','security'])
        del obs['security'];self.assertTrue(compile_one(a,obs)[2])
    def test_missing_ids_or_unknown_routes_are_not_synthesized(self):
        self.assertTrue(compile_answers([], [{'id':'Q1'}], observed(),policy_from_observations,validate_evidence)[2])
        a={'id':'Q1','kind':'unknown','value':{'arbitrary':123},'evidence':[]}
        self.assertTrue(compile_one(a,observed())[2])
    def test_issues_uses_full_policy_and_all_dependencies(self):
        obs=observed();obs['compare']['absolute_gap']=.35
        a={'id':'Q1','kind':'issues','status':'answered','value':{'issues':[]},'evidence':[]}
        out,_,errors=compile_one(a,obs);self.assertFalse(errors)
        self.assertIn('DISAGREEMENT',out[0]['value']['issues'])
        self.assertEqual(out[0]['evidence'],['validate','security','predict','compare','sensitivity'])
    def test_group_wrong_parameters_rejected(self):
        obs=observed();obs['group_test']['rows'][0]['percent']=-.1
        self.assertTrue(compile_one({'id':'Q1','kind':'group','value':{},'evidence':[]},obs)[2])
    def test_wrong_model_routing_is_not_replaced_from_question_labels(self):
        a={'id':'Q1','kind':'gap','status':'answered','value':{'absolute_gap':999},'evidence':[]}
        out,_,_=compile_one(a,observed());self.assertIn('absolute_gap',out[0]['value']);self.assertNotIn('probability',out[0]['value'])
    def test_three_turn_delivery_still_fits_nine_calls(self):
        a=lambda i,kind,value:{'id':f'Q{i}','kind':kind,'status':'answered','value':value,'evidence':[]}
        actions=[('validate',{}),('security',{}),('predict',{}),('finish',proposal([a(1,'probability',{'probability':999})])),
                 ('compare',{}),('sensitivity',{}),('finish',proposal([a(2,'sensitivity',{'top_feature':'WRONG','any_flip':True})])),
                 ('verify',proposal([])),('finish',proposal([a(3,'decision',{'decision':'ESCALATE'})]))]
        client=FakeClient(actions);r=run_episode(FakeBox(),episode(3),'creditguard',client,'')
        self.assertEqual(r['llm_calls'],9);self.assertTrue(all(t['final'] is not None for t in r['turns']))
        self.assertEqual(r['turns'][0]['final']['answers'][0]['value'],{'probability':.1})
        self.assertNotIn('UNSEEN_FUTURE_2',client.prompts[0])

if __name__=='__main__':unittest.main()
