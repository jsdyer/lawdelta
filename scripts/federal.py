"""Collect selected English Privacy Act sections from Justice Canada's official editions."""
import datetime as dt
import gzip
import hashlib
from html.parser import HTMLParser
import json
import re
import time
import urllib.request
from urllib.error import HTTPError
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAW = 'https://laws-lois.justice.gc.ca/eng/acts/P-21/'
XML = 'https://laws-lois.justice.gc.ca/eng/XML/P-21.xml'
JUSTICE_REPOSITORY = 'https://raw.githubusercontent.com/justicecanada/laws-lois-xml/main/eng/acts/P-21.xml'
LIMS = '{http://justice.gc.ca/lims}'
SECTIONS = ('4', '6', '8', '12', '27', '69', '72')
HISTORICAL = ('2019-06-17', '2019-06-21', '2022-10-01', '2023-09-01', '2025-03-06')
NORMAL_TAGS = {'Section','Subsection','Paragraph','Subparagraph','Clause','Subclause',
               'ContinuedSectionSubsection','ContinuedParagraph','ContinuedSubparagraph'}


def clean(value):
    return ' '.join(value.replace('\ufeff','').split())


def digest(value):
    return hashlib.sha256(value).hexdigest()


class PrintedParagraphs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paragraphs = []
        self.kind = None
        self.hidden = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'p':
            if self.kind is not None:
                raise ValueError('Nested Justice Laws paragraph')
            style = attrs.get('class')
            if style not in NORMAL_TAGS | {'MarginalNote'}:
                raise ValueError(f'Unsupported Justice Laws paragraph {style}')
            self.kind = 'note' if style == 'MarginalNote' else 'text'
            self.parts = []
        if tag == 'span' and attrs.get('class') == 'wb-invisible':
            self.hidden = True

    def handle_data(self, data):
        if self.kind is not None and not self.hidden:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == 'span':
            self.hidden = False
        if tag == 'p' and self.kind is not None:
            self.paragraphs.append([self.kind, clean(''.join(self.parts))])
            self.kind = None


def historical_edition(raw, start):
    html = raw.decode('utf-8-sig')
    period = re.search(r'Version of document from (\d{4}-\d{2}-\d{2}) to (\d{4}-\d{2}-\d{2}):', html)
    if not period or period[1] != start or period[2] < start or 'Privacy Act' not in html:
        raise ValueError('Unexpected Justice Laws archived edition')
    records = {}
    for number in SECTIONS:
        anchor = f'id="s-{number}"'
        if html.count(anchor) != 1:
            raise ValueError(f'Missing or ambiguous archived section {number}')
        marker = html.index(anchor)
        left = html.rfind('<p class="MarginalNote">', 0, marker)
        right = html.find('<div class="HistoricalNote">', marker)
        if left < 0 or right < 0 or html[left:right].count('id="s-') != 1:
            raise ValueError(f'Cannot isolate archived section {number}')
        parser = PrintedParagraphs()
        parser.feed(html[left:right])
        records[number] = parser.paragraphs
    edition = {'id': start, 'kind': 'historical', 'from': start, 'through': period[2],
               'source': LAW + start.replace('-', '') + '/P1TT3xt3.html'}
    return edition, records


def xml_paragraphs(section):
    rows = []
    first = True
    number = section.findtext('Label')

    def visit(node):
        nonlocal first
        for item in node:
            if item.tag == 'MarginalNote':
                rows.append(['note', clean(''.join(item.itertext()))])
            elif item.tag == 'Text':
                label = node.findtext('Label', '') if node is not section else ''
                prefix = ([number] if first else []) + ([label] if label else [])
                rows.append(['text', clean(' '.join([*prefix, ''.join(item.itertext())]))])
                first = False
            elif item.tag in NORMAL_TAGS:
                visit(item)
            elif item.tag not in ('Label','HistoricalNote'):
                raise ValueError(f'Unsupported Justice Laws XML provision {item.tag}')
    visit(section)
    return rows


def xml_edition(raw, source=XML):
    root = ET.fromstring(raw)
    if root.tag != 'Statute' or root.findtext('.//ShortTitle') != 'Privacy Act':
        raise ValueError('Unexpected Justice Laws XML statute')
    current = root.attrib[LIMS + 'current-date']
    dt.date.fromisoformat(current)
    edition = {'id': 'xml-' + current, 'kind': 'xml', 'current_to': current, 'source': source,
               'act_last_amended': root.attrib[LIMS + 'lastAmendedDate'], 'section_last_amended': {}}
    records = {}
    for section in root.findall('Body/Section'):
        number = section.findtext('Label')
        if number in SECTIONS:
            if number in records:
                raise ValueError(f'Duplicate XML section {number}')
            records[number] = xml_paragraphs(section)
            edition['section_last_amended'][number] = section.get(LIMS + 'lastAmendedDate')
    return edition, records


def append_edition(archive, raw, checked, parser, *args):
    edition, texts = parser(raw, *args)
    if set(texts) != set(SECTIONS):
        raise ValueError('Incomplete federal edition')
    section_keys = {}
    for n, rows in texts.items():
        if (not rows or rows[0][0] != 'note'
                or not re.match(r'^'+n+r'\b', next((text for kind,text in rows if kind=='text'), ''))
                or any(not text for _,text in rows)):
            raise ValueError('Incomplete federal section ' + n)
        key = digest(json.dumps(rows, ensure_ascii=False, separators=(',', ':')).encode())
        archive['texts'][key] = rows
        section_keys[n] = key
    edition.update(sections=section_keys, sha256=digest(raw), retrieved_at=checked)
    comparable = ('kind','source','through','current_to','sections','section_last_amended','act_last_amended')
    for previous in archive['editions']:
        if previous['id'].split(':', 1)[0] == edition['id']:
            # Two official distribution URLs can carry the same consolidation.
            if all(previous.get(k) == edition.get(k) for k in comparable
                   if k != 'source' or edition['kind'] != 'xml'):
                return previous['id']
    if any(e['id'] == edition['id'] for e in archive['editions']):
        # Keep a corrected official edition available beside the prior observation.
        edition['id'] += ':' + edition['sha256'][:12]
    archive['editions'].append(edition)
    return edition['id']


def fetch(url):
    request = urllib.request.Request(url, headers={'User-Agent':'Law Delta source collector (https://coolcode.ca/lawdelta/)'})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def current_xml():
    try:
        return fetch(XML), XML
    except HTTPError as error:
        if error.code not in (403, 502, 503, 504):
            raise
        print(f'Justice Laws XML returned HTTP {error.code}. Checking Justice Canada’s public XML repository.')
        return fetch(JUSTICE_REPOSITORY), JUSTICE_REPOSITORY


def refresh(path=ROOT/'data/federal/privacy-act.json'):
    archive = json.loads(path.read_text()) if path.exists() else {'sections':list(SECTIONS), 'editions':[], 'texts':{}}
    if archive['sections'] != list(SECTIONS):
        raise ValueError('Archive section set changed. Migrate and verify saved editions before extending this archive.')
    checked = dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
    for day in HISTORICAL:
        if not any(e['id']==day and set(e['sections'])==set(SECTIONS) for e in archive['editions']):
            append_edition(archive, fetch(LAW+day.replace('-','')+'/P1TT3xt3.html'), checked, historical_edition, day)
            time.sleep(1)
    raw, source = current_xml()
    edition, _ = xml_edition(raw, source)
    if any(e.get('current_to','') > edition['current_to'] for e in archive['editions']):
        raise ValueError('Federal XML consolidation moved backwards')
    archive['latest_xml_id'] = append_edition(archive, raw, checked, xml_edition, source)
    archive['editions'].sort(key=lambda e: e.get('from') or e['current_to'])
    archive.update(checked_at=checked, xml_current_to=edition['current_to'], xml_checked_sha256=digest(raw),
                   xml_checked_url=source)
    source_dir = path.parent/'xml'
    source_dir.mkdir(exist_ok=True)
    raw_file = source_dir/(digest(raw)+'.xml.gz')
    if not raw_file.exists():
        raw_file.write_bytes(gzip.compress(raw, mtime=0))
    target = path.with_suffix('.tmp')
    target.write_text(json.dumps(archive, ensure_ascii=False, indent=1)+'\n')
    target.replace(path)


if __name__ == '__main__':
    refresh()
