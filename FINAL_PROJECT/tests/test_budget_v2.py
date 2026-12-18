import copy
import unittest
from test_robustness import FakeBox,FakeClient,proposal,episode
from budget_aware_agent import run_episode

def answer(i,value,evidence):return {'id':f'Q{i}','status':'answered','value':value,'evidence':evidence}

class BudgetV2Tests(unittest.TestCase):
    def test_staged_three_turns_fit_exactly_nine_actions(self):
        answers=[answer(1,{'probability':.1},['predict']),answer(2,{'absolute_gap':.02},['compare']),answer(3,{'decision':'AUTO'},['validate','security','predict','compare','sensitivity'])]
        actions=[('validate',{}),('security',{}),('predict',{}),('finish',proposal([answers[0]])),('compare',{}),('sensitivity',{}),('finish',proposal([answers[1]])),('verify',proposal([])),('finish',proposal([answers[2]]))]
        c=FakeClient(actions);r=run_episode(FakeBox(),episode(3),'creditguard',c,'')
        self.assertEqual(r['tool_calls'],9);self.assertTrue(all(t['final'] for t in r['turns']))
        self.assertEqual([t['final']['answers'] for t in r['turns']],[[a] for a in answers])
        self.assertEqual(r['turns'][0]['final']['review_stage'],'provisional')
        self.assertEqual(r['turns'][-1]['final']['review_stage'],'complete')
        self.assertNotIn('UNSEEN_FUTURE_2',c.prompts[0]);self.assertIn('Reserve 3 finish',c.prompts[0])

    def test_final_turn_keeps_original_core_guard(self):
        c=FakeClient([('validate',{}),('security',{})]+[('finish',proposal([answer(1,{'probability':.1},[])]))]*7)
        r=run_episode(FakeBox(),episode(),'creditguard',c,'')
        self.assertIsNone(r['turns'][0]['final']);self.assertEqual(r['tool_calls'],9)

    def test_missing_current_id_is_rejected_never_auto_filled(self):
        ep=episode(2);ep['turns'][0]['questions'].append({'id':'OTHER','text':'another'})
        c=FakeClient([('validate',{}),('security',{})]+[('finish',proposal([answer(1,{'valid':True},['validate'])]))]*7)
        r=run_episode(FakeBox(),ep,'creditguard',c,'')
        self.assertIsNone(r['turns'][0]['final']);self.assertEqual(r['tool_calls'],9)
        self.assertTrue(all(s['verification'].get('answer_contract_error') for s in r['trace'][2:]))

if __name__=='__main__':unittest.main()
