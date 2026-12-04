import unittest

import interactive_app


class InteractiveAppTests(unittest.TestCase):
    def test_all_vlm_assets_exist(self):
        assets, labels = interactive_app._asset_choices()
        self.assertEqual(len(assets), 5)
        self.assertEqual(len(labels), 5)
        self.assertTrue(all(path.is_file() for path in assets))

    def test_application_entrypoints_exist(self):
        self.assertTrue((interactive_app.ROOT / "start_app.bat").is_file())
        self.assertTrue((interactive_app.ROOT / "start_app.sh").is_file())

