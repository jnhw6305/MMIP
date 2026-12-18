import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import prepare_budget_v2_materials as materials

class MaterialGateTests(unittest.TestCase):
    def test_incomplete_pairs_cannot_generate_updated_claims(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            (out/'status.json').write_text(json.dumps({'status':'paused_quota','completed':2}),encoding='utf-8')
            with patch.object(materials,'OUT',out):
                with self.assertRaisesRegex(AssertionError,'Incomplete'):materials.main()
            self.assertEqual([f.name for f in out.iterdir()],['status.json'])

if __name__=='__main__':unittest.main()
