import gzip
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from federal import ROOT, SECTIONS, digest, xml_edition, append_edition, historical_edition, PrintedParagraphs

class FederalHistory(unittest.TestCase):
    def test_justice_xml_fallback_records_the_actual_source_without_duplicate_editions(self):
        from unittest.mock import patch, call
        from urllib.error import HTTPError
        from xml.etree.ElementTree import ParseError
        from federal import current_xml, XML, JUSTICE_REPOSITORY
        folder = ROOT / 'data/federal'
        article = json.loads((folder / 'privacy-act.json').read_text())
        raw = gzip.decompress((folder / 'xml' / (article['xml_checked_sha256'] + '.xml.gz')).read_bytes())
        with patch('federal.fetch',side_effect=[HTTPError(XML,403,'',{},None),raw]) as read:
            self.assertEqual(current_xml(), (raw,JUSTICE_REPOSITORY))
            self.assertEqual(read.call_args_list,[call(XML),call(JUSTICE_REPOSITORY)])
        with patch('federal.fetch',return_value=b'bad') as read:
            with self.assertRaises(ParseError):
                xml_edition(*current_xml())
            read.assert_called_once_with(XML)
        archive = dict(editions=[],texts={})
        append_edition(archive,raw,'first',xml_edition,JUSTICE_REPOSITORY)
        append_edition(archive,raw,'second',xml_edition,XML)
        self.assertEqual(len(archive['editions']),1)
        self.assertEqual(archive['editions'][0]['source'],JUSTICE_REPOSITORY)

    def test_published_xml_reproduces_its_date_and_selected_text(self):
        path = ROOT/'data/federal'
        a = json.loads((path/'privacy-act.json').read_text())
        ed = next(e for e in a['editions'] if e['id'] == a['latest_xml_id'])
        raw = gzip.decompress((path/'xml'/(ed['sha256']+'.xml.gz')).read_bytes())
        self.assertEqual(digest(raw), ed['sha256'])
        metadata, actual = xml_edition(raw)
        self.assertEqual(metadata['current_to'], ed['current_to'])
        for n in SECTIONS:
            self.assertEqual(actual[n], a['texts'][ed['sections'][n]])

    def test_corrected_edition_retains_the_previous_text(self):
        archive = {'editions':[], 'texts':{}}
        def parser(raw):
            return {'kind':'xml','current_to':'2030-04-01','id':'xml-2030-04-01'}, {n:[['note','Heading'],['text',n+' '+raw.decode()]] for n in SECTIONS}
        first = append_edition(archive,b'original','now',parser)
        correction = append_edition(archive,b'correction','later',parser)
        self.assertNotEqual(first,correction)
        self.assertEqual(append_edition(archive,b'original','third',parser),first)
        self.assertEqual(len(archive['editions']),2)

    def test_invalid_editions_and_unmatched_sections_fail_closed(self):
        with self.assertRaises(ValueError):
            historical_edition(b'Privacy Act. Version of document from 2000-01-01 to 2000-01-02:', '2000-01-01')
        with self.assertRaises(ValueError):
            historical_edition(b'Access to Information Act.', '2000-01-01')
        with self.assertRaises(ValueError):
            xml_edition(b'<Statute><ShortTitle>Other Act</ShortTitle></Statute>')

    def test_archived_markup_keeps_inline_text_and_skips_screen_reader_prefix(self):
        p = PrintedParagraphs()
        p.feed('<p class="MarginalNote"><span class="wb-invisible">Marginal note:</span>Access</p><p class="Section"><b>27</b> A <i>test</i>.</p>')
        self.assertEqual(p.paragraphs,[['note','Access'],['text','27 A test.']])
