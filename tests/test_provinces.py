import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from provinces import SOURCES, parse, titles, save
from provision_watch import capture


class ProvinceTests(unittest.TestCase):
    def test_sources_and_coverage(self):
        folder=ROOT/'data/provinces'
        for code,(_,_,minimum) in SOURCES.items():
            d=json.loads((folder/(code+'.json')).read_text())
            self.assertGreaterEqual(len(d['records']),minimum)
            self.assertTrue(all(t and u.startswith('https://') for t,u in d['records']))
            w=json.loads((folder/(code+'-watch.json')).read_text())
            self.assertTrue(w['versions'])
            self.assertEqual(len(w['checked_sha256']),64)

    def test_labels_and_links(self):
        html=b'<li>Example Act <a href="/legc/example file.pdf">PDF</a> (future)</li>'
        result=list(titles('ns',parse('ns',html)))
        self.assertEqual(result,[['Example Act (future)','https://nslegislature.ca/legc/example%20file.pdf']])
        self.assertRaises(ValueError,lambda:list(titles('ns',parse('ns',html.replace(b'/legc/',b'https://example.org/legc/')))))

    def test_title_changes_and_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            save('mb',dict(records=[['Act','old']],checked_at='a'),folder)
            save('mb',dict(records=[['Act','new']],checked_at='b'),folder)
            path=folder/'mb.json'
            before=path.read_bytes()
            self.assertEqual(json.loads(before)['comparison']['absent'],[['Act','old']])
            with self.assertRaises(ValueError):
                save('mb',dict(records=[],checked_at='c'),folder)
            self.assertEqual(path.read_bytes(),before)

    def test_distinct_observations_and_ambiguous_capture(self):
        raw=b'11(1) The head of a public body shall make every reasonable effort to respond to a request in writing within 45 days after receiving it unless'
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            for text in [raw,raw,raw.replace(b'45',b'46')]:
                capture('mb',lambda _:text,folder)
            path=folder/'mb-watch.json'
            before=path.read_bytes()
            self.assertEqual(len(json.loads(before)['versions']),2)
            for bad in [b'no match',raw+b' '+raw]:
                with self.assertRaises(ValueError):
                    capture('mb',lambda _:bad,folder)
                self.assertEqual(path.read_bytes(),before)
