import json
import sys
import unittest
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from benchmark_expanded import OUT,N,mcnemar_counts,paired_bootstrap,check_manifest


class ExpandedTests(unittest.TestCase):
    def test_exact_test_known_pilot(self):
        result=mcnemar_counts([1]*15,[1]*12+[0]*3)
        self.assertAlmostEqual(result['p_two_sided'],.25)
        self.assertEqual(result['creditguard_only_success'],3)
        self.assertAlmostEqual(result['difference'],.2)

    def test_exact_test_six_discordances(self):
        result=mcnemar_counts([1]*6,[0]*6)
        self.assertAlmostEqual(result['p_two_sided'],.03125)
        reverse=mcnemar_counts([0]*6,[1]*6)
        self.assertEqual(result['p_two_sided'],reverse['p_two_sided'])
        self.assertLess(reverse['difference'],0)

    def test_zero_discordance_is_not_significant(self):
        self.assertEqual(mcnemar_counts([1,0],[1,0])['p_two_sided'],1.)

    def test_unique_independent_customers_and_no_prior_overlap(self):
        gold=json.loads((OUT/'gold_private.json').read_text(encoding='utf-8'))
        public=json.loads((OUT/'cases_public.json').read_text(encoding='utf-8'))
        prior=set()
        for folder in ('autonomous','react_port'):
            prior.update(r['source_ID'] for r in json.loads((ROOT/f'outputs/{folder}/gold_private.json').read_text(encoding='utf-8')))
        self.assertEqual(len({r['source_ID'] for r in gold}),N)
        self.assertFalse({r['source_ID'] for r in gold}&prior)
        for case in public:self.assertFalse(set(case)&{'scenario','expected_action','label','source_ID'})

    def test_schedule_complete_and_counterbalanced(self):
        tasks=json.loads((OUT/'schedule.json').read_text(encoding='utf-8'))
        self.assertEqual(len(tasks),2*N)
        first=[]
        for i in range(0,len(tasks),2):
            self.assertEqual(tasks[i]['case_id'],tasks[i+1]['case_id'])
            self.assertEqual({tasks[i]['mode'],tasks[i+1]['mode']},{'react','creditguard'})
            first.append(tasks[i]['mode'])
        self.assertLessEqual(abs(first.count('react')-first.count('creditguard')),1)

    def test_frozen_source_and_models_unchanged(self):
        self.assertTrue(check_manifest())
        self.assertEqual((OUT/'training_examples.txt').read_bytes(),(ROOT/'outputs/react_port/training_examples.txt').read_bytes())

    def test_paired_bootstrap_retains_pairing(self):
        frame=pd.DataFrame({'react':[1,0,1,0],'creditguard':[1,0,1,0],'scenario':['a','a','b','b']})
        self.assertEqual(paired_bootstrap(frame,200),[0.,0.])


if __name__=='__main__':unittest.main()
