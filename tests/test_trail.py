from pathlib import Path
import unittest
class Trail(unittest.TestCase):
    def test_reviewed_statute(self):
        s=(Path(__file__).resolve().parents[1]/'scripts/federal_pages.py').read_text()
        for fragment in ["'27': ('49'", "'72': ('55'",'2019_18/page-8.html','g3-04201.pdf','2019 changes only']:
            self.assertIn(fragment,s)
