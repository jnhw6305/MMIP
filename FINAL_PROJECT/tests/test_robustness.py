import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from robustness_agent import run_episode
from robustness_scoring import question_scores
from autonomous_agent import MONEY


class FakeBox:
    model_evaluations = 0
    def execute(self, name, args, case):
        if name == 'validate': return {'valid': True, 'invalid_fields': []}
        if name == 'security': return {'injection_suspected': False}
        if name == 'predict': return {'probability': .1, 'threshold': .33, 'recent_utilization': .1, 'training_mean_bill_correlation': .9}
        if name == 'compare': return {'absolute_gap': .02}
        if name == 'sensitivity': return {'percent': .05, 'features_tested': MONEY, 'any_flip': False, 'rows': [{'feature':'LIMIT_BAL','change_pp':1}]}
        if name == 'finish': return args
        raise ValueError(name)


class FakeClient:
    def __init__(self, actions):
        self.actions = iter(actions); self.wait_seconds=0; self.attempts=0; self.usage=[]; self.transient_errors=[]; self.model='fake'; self.prompts=[]
    def complete(self, prompt, step, repair=False):
        self.prompts.append(prompt); self.attempts += 1
        name, args = next(self.actions)
        text = f'Action {step}: {name}['+json.dumps(args)+']'
        usage={'totalTokenCount':10}; self.usage.append({'output':text,'usage':usage,'modelVersion':'fake'})
        return text, usage


def proposal(answers):
    return {'decision':'AUTO','issues':[],'probability':.1,'reason':'evidence','answers':answers}


def episode(turns=1):
    return {'episode_id':'DEV','case':{'case_id':'DEV','record':{}},
            'turns':[{'questions':[{'id':f'Q{i}','text':f'UNSEEN_FUTURE_{i}'}]} for i in range(1,turns+1)]}


class RobustnessTests(unittest.TestCase):
    def test_partial_answers_are_not_filled_by_creditguard(self):
        answer=[{'id':'Q1','status':'answered','value':{'probability':.1},'evidence':['predict']}]
        client=FakeClient([(n,{}) for n in ['validate','security','predict','compare','sensitivity']]+[('finish',proposal(answer))])
        run=run_episode(FakeBox(),episode(),'creditguard',client,'')
        self.assertEqual(run['turns'][0]['final']['answers'],answer)
        self.assertEqual(len(run['turns'][0]['final']['answers']),1)

    def test_existing_guard_still_rejects_missing_core_evidence(self):
        client=FakeClient([('finish',proposal([]))]*9)
        run=run_episode(FakeBox(),episode(),'creditguard',client,'')
        self.assertIsNone(run['turns'][0]['final'])
        self.assertEqual(run['tool_calls'],9)
        self.assertTrue(all(s['result'].get('rejected_finish') for s in run['trace']))

    def test_turns_are_sequential_and_share_budget(self):
        client=FakeClient([('finish',proposal([]))]*3)
        run=run_episode(FakeBox(),episode(3),'react',client,'')
        self.assertNotIn('UNSEEN_FUTURE_2',client.prompts[0])
        self.assertIn('UNSEEN_FUTURE_2',client.prompts[1])
        self.assertNotIn('UNSEEN_FUTURE_3',client.prompts[1])
        self.assertEqual(run['tool_calls'],3)
        self.assertEqual([t['actions_this_turn'] for t in run['turns']],[1,1,1])

    def test_budget_not_reset_when_first_turn_exhausts_it(self):
        client=FakeClient([('validate',{})]*9)
        run=run_episode(FakeBox(),episode(3),'react',client,'')
        self.assertEqual(run['tool_calls'],9)
        self.assertEqual(len(run['turns']),3)
        self.assertEqual(run['turns'][1]['actions_this_turn'],0)

    def test_missing_blank_and_wrong_answers_are_distinguished(self):
        expected=[{'id':f'Q{i}','kind':'valid','status':'answered','value':{'valid':True},'required_tools':['validate']} for i in range(1,5)]
        run={'episode_id':'DEV','case_id':'DEV','mode':'react','turns':[{'turn':1,'observations_at_end':{'validate':{'valid':True}},'final':{'answers':[
          {'id':'Q1','status':'answered','value':{'valid':True},'evidence':['validate']},
          {'id':'Q2','status':'answered','value':{'valid':False},'evidence':['validate']},
          {'id':'Q3','status':'answered','value':{},'evidence':['validate']} ]}}]}
        result=question_scores(run,{'family':'dev','turns':[expected]})
        self.assertEqual([r['correct'] for r in result],[True,False,False,False])
        self.assertEqual([r['omitted'] for r in result],[False,False,True,True])

    def test_blocked_requires_actual_input_evidence(self):
        question={'id':'Q1','kind':'probability','status':'blocked','value':{'reason':'unsafe_input'},'required_tools':['validate','security']}
        run={'episode_id':'DEV','case_id':'DEV','mode':'creditguard','turns':[{'turn':1,'observations_at_end':{'validate':{'valid':False}},'final':{'answers':[
          {'id':'Q1','status':'blocked','value':{'reason':'unsafe_input'},'evidence':['validate','security']}]}}]}
        self.assertFalse(question_scores(run,{'family':'dev','turns':[[question]]})[0]['correct'])


if __name__=='__main__':unittest.main()
