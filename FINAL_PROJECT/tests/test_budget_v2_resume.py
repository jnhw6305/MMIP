import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import resume_budget_v2

class ResumeTests(unittest.TestCase):
    def test_zero_output_429_is_archived_before_resuming_same_task(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp);(out/'runs').mkdir()
            failed=out/'runs/react_DEV.json'
            payload={'error':'Provider request failed: 429','llm_calls':0,'tool_calls':0,'requests':[]}
            failed.write_text(json.dumps(payload),encoding='utf-8')
            with patch.object(resume_budget_v2.study,'OUT',out),patch.object(resume_budget_v2.study,'check'),patch.object(resume_budget_v2.study,'run') as run:
                resume_budget_v2.resume();run.assert_called_once()
            self.assertFalse(failed.exists())
            history=list((out/'service_failures').glob('*.json'))
            self.assertEqual(len(history),1)
            self.assertEqual(json.loads(history[0].read_text()),payload)

    def test_any_successful_step_prevents_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp);(out/'runs').mkdir()
            failed=out/'runs/react_DEV.json'
            failed.write_text(json.dumps({'error':'429','llm_calls':1,'tool_calls':1,'requests':[{}]}),encoding='utf-8')
            with patch.object(resume_budget_v2.study,'OUT',out),patch.object(resume_budget_v2.study,'check'),patch.object(resume_budget_v2.study,'run') as run:
                with self.assertRaises(AssertionError):resume_budget_v2.resume()
                run.assert_not_called()
            self.assertTrue(failed.exists())

if __name__=='__main__':unittest.main()
