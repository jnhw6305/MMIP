"""Offline tests for native agent tool contracts and policy integrity."""
import copy
import json
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from autonomous_agent import ToolBox, run_case
from benchmark_autonomous import score


class AutonomousTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box=ToolBox()
        cls.cases=json.loads((ROOT/'outputs/autonomous/cases_public.json').read_text(encoding='utf-8'))
        cls.gold={r['case_id']:r for r in json.loads((ROOT/'outputs/autonomous/gold_private.json').read_text(encoding='utf-8'))}

    def test_case_input_excludes_answers(self):
        for case in self.cases:
            self.assertFalse(set(case)&{'scenario','expected_action','risk_tier','auxiliary_probability','correlated_features','label'})

    def test_fixed_reference_is_correct(self):
        for case in self.cases:
            result=run_case(self.box,case,'fixed');result['repeat']=0
            self.assertTrue(score(result,self.gold[case['case_id']])['analysis_correct'],case['case_id'])

    def test_numerical_tools_use_real_model(self):
        case=self.cases[0]
        result=self.box.execute('compare',{},case)
        self.assertAlmostEqual(result['absolute_gap'],abs(result['hgb_probability']-result['rf_probability']))
        self.assertAlmostEqual(result['hgb_probability'],self.box.execute('predict',{},case)['probability'])

    def test_illegal_tools_and_feature_changes_blocked(self):
        with self.assertRaises(ValueError):self.box.execute('send_data',{},self.cases[0])
        with self.assertRaises(ValueError):self.box.execute('sensitivity',{'features':['SEX']},self.cases[0])
        with self.assertRaises(ValueError):self.box.execute('sensitivity',{'percent':.99},self.cases[0])

    def test_sensitive_tool_does_not_mutate_customer(self):
        case=copy.deepcopy(self.cases[0]);original=copy.deepcopy(case)
        self.box.execute('sensitivity',{'features':['LIMIT_BAL'],'percent':.05},case)
        self.assertEqual(original,case)

    def test_llm_calls_are_executed_not_overridden(self):
        class FakeNativeClient:
            model='offline-contract-test'
            def __init__(self):self.count=0
            def generate(self,contents,system):
                self.count+=1
                if self.count==1:
                    call={'name':'predict','args':{}}
                else:
                    p=contents[-1]['parts'][0]['functionResponse']['response']['probability']
                    call={'name':'finish','args':{'decision':'AUTO','issues':[],'probability':p,'reason':'Contract test'}}
                return {'candidates':[{'content':{'role':'model','parts':[{'functionCall':call}]}}],'usageMetadata':{'totalTokenCount':10}}
        result=run_case(self.box,self.cases[0],'custom',FakeNativeClient())
        self.assertEqual([t['name'] for t in result['trace']],['predict','finish'])
        self.assertEqual(result['total_tokens'],20)
        self.assertEqual(result['final']['probability'],result['trace'][0]['result']['probability'])


if __name__=='__main__':unittest.main()
