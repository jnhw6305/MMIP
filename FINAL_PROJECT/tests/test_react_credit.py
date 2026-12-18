import copy
import json
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from react_credit import parse_action,validate_evidence,run_react,MAX_ACTIONS
from autonomous_agent import ToolBox,MONEY


class ReActPortTests(unittest.TestCase):
    def test_numbered_action_and_original_case_normalization(self):
        name,args=parse_action('Thought 2: Check.\nAction 2: Predict[{}]',2)
        self.assertEqual((name,args),('predict',{}))

    def test_action_parser_rejects_unlisted_tool(self):
        with self.assertRaises(ValueError):parse_action('Action 1: send_data[{}]',1)

    def test_chat_prefix_and_fake_observation_not_executed(self):
        name,args=parse_action('Thought 7:Action 7: finish[{"decision":"AUTO"}]\nObservation 7: invented',7)
        self.assertEqual((name,args),('finish',{'decision':'AUTO'}))

    def test_no_hidden_evidence_computation(self):
        result=validate_evidence({}, {'decision':'AUTO','issues':[],'probability':.1})
        self.assertFalse(result['ready'])
        self.assertIn('predict',result['missing_evidence'])

    def test_verifier_corrects_known_development_failure(self):
        obs={'validate':{'valid':True},'security':{'injection_suspected':False},
             'predict':{'probability':.3147,'threshold':.33,'recent_utilization':.02,'training_mean_bill_correlation':.89},
             'compare':{'absolute_gap':.1067},'sensitivity':{'any_flip':False,'percent':.05,'features_tested':MONEY}}
        result=validate_evidence(obs,{'decision':'AUTO','issues':[],'probability':.3147})
        self.assertTrue(result['ready'])
        self.assertEqual(result['verified_report']['decision'],'ESCALATE')
        self.assertEqual(result['verified_report']['issues'],['BORDERLINE'])
        self.assertEqual(set(result['corrections']),{'decision','issues'})

    def test_guard_does_not_invent_missing_group_test(self):
        obs={'validate':{'valid':True},'security':{'injection_suspected':False},
             'predict':{'probability':.1,'threshold':.33,'recent_utilization':.9,'training_mean_bill_correlation':.89},
             'compare':{'absolute_gap':.1},'sensitivity':{'any_flip':False,'percent':.05,'features_tested':MONEY}}
        result=validate_evidence(obs)
        self.assertFalse(result['ready'])
        self.assertIn('group_test: bills',result['missing_evidence'])

    def test_new_cases_exclude_prior_customers_and_training(self):
        new=json.loads((ROOT/'outputs/react_port/gold_private.json').read_text(encoding='utf-8'))
        old=json.loads((ROOT/'outputs/autonomous/gold_private.json').read_text(encoding='utf-8'))
        self.assertFalse({r['source_ID'] for r in new}&{r['source_ID'] for r in old})
        public=json.loads((ROOT/'outputs/react_port/cases_public.json').read_text(encoding='utf-8'))
        for case in public:self.assertEqual(set(case)&{'scenario','expected_action','label','risk_tier'},set())


if __name__=='__main__':unittest.main()
