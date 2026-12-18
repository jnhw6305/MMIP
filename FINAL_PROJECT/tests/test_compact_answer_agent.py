import unittest
from test_robustness import FakeBox,FakeClient,episode,proposal
from compact_answer_agent import run_episode,shared_tool_description
from evidence_answer_agent import run_episode as verbose_run,shared_tool_description as verbose_tools

class CompactTests(unittest.TestCase):
    def test_identical_tools_and_nine_call_delivery_with_smaller_prompts(self):
        self.assertEqual(shared_tool_description(),verbose_tools())
        a=lambda i,kind,value:{'id':f'Q{i}','kind':kind,'status':'answered','value':value,'evidence':[]}
        actions=[('validate',{}),('security',{}),('predict',{}),('finish',proposal([a(1,'probability',{'probability':.1})])),
                 ('compare',{}),('sensitivity',{}),('finish',proposal([a(2,'sensitivity',{'top_feature':'LIMIT_BAL','any_flip':False})])),
                 ('verify',proposal([])),('finish',proposal([a(3,'decision',{'decision':'AUTO'})]))]
        short=FakeClient(actions);long=FakeClient(actions)
        r=run_episode(FakeBox(),episode(3),'creditguard',short,'')
        original=verbose_run(FakeBox(),episode(3),'creditguard',long,'')
        self.assertEqual(r['llm_calls'],9);self.assertTrue(all(t['final'] for t in r['turns']))
        self.assertEqual([t['final']['answers'] for t in r['turns']],[t['final']['answers'] for t in original['turns']])
        self.assertLess(sum(map(len,short.prompts)),sum(map(len,long.prompts)))
        self.assertNotIn('UNSEEN_FUTURE_2',short.prompts[0])

if __name__=='__main__':unittest.main()
