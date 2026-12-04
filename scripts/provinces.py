"""Collect title links only. A missing link says nothing about repeal."""
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, quote
from urllib.request import Request, urlopen
import hashlib, json, re, time

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    'mb': ('Manitoba', 'https://web2.gov.mb.ca/laws/statutes/index_ccsm.php', 400),
    'nb': ('New Brunswick', 'https://laws.gnb.ca/en/titles?corpus=statutes', 300),
    'nl': ('Newfoundland and Labrador', 'https://www.assembly.nl.ca/legislation/sr/titleindex.htm', 350),
    'ns': ('Nova Scotia', 'https://nslegislature.ca/legislative-business/bills-statutes/consolidated-public-statutes', 400),
}


def clean(s):
    return ' '.join(s.split())


class Links(HTMLParser):
    """Capture anchor text and surrounding list labels for NS format links."""
    def __init__(self):
        super().__init__()
        self.rows, self.lists, self.stack = [], [], []
        self.href, self.text = '', []

    def handle_starttag(self, tag, attrs):
        if tag == 'li':
            self.stack.append(([], []))
        if tag == 'a':
            self.href, self.text = dict(attrs).get('href') or '', []

    def handle_data(self, text):
        if self.href:
            self.text.append(text)
        if self.stack:
            self.stack[-1][0].append(text)

    def handle_endtag(self, tag):
        if tag == 'a' and self.href:
            item = (self.href.strip(), clean(''.join(self.text)))
            self.rows.append(item)
            if self.stack:
                self.stack[-1][1].append(item)
            self.href = ''
        if tag == 'li' and self.stack:
            text, links = self.stack.pop()
            self.lists.append((clean(''.join(text)), links))


def parse(code, raw):
    parser = Links()
    try:
        text = raw.decode('utf-8')
    except UnicodeDecodeError:
        text = re.sub(r'[\udc80-\udcff]+', lambda m: m[0].encode('utf-8','surrogateescape').decode('cp1252'), raw.decode('utf-8','surrogateescape'))
    parser.feed(text)
    return parser


def titles(code, parser):
    base = SOURCES[code][1]
    pairs = []
    if code == 'ns':
        for label, links in parser.lists:
            files = [u for u, _ in links if '/legc/' in u.lower() and u.lower().endswith('.pdf')]
            if files and 'Act' in label:
                # Preserve commencement and repeal notes from the index.
                title = clean(re.sub(r'\b(?:HTML|PDF)\b', '', label))
                pairs.append((files[0], title))
    else:
        for url, label in parser.rows:
            path = urlsplit(url).path.lower()
            if code == 'mb' and re.fullmatch(r'ccsm/[a-z0-9.-]+\.php', path) and 'lang=en' in url:
                pairs.append((url,label))
            if code == 'nb' and path.startswith('/en/document/cs/'):
                pairs.append((url,label))
            if code == 'nl' and '/sr/statutes/' in path and path.endswith('.htm'):
                pairs.append((url,label))
    for url, title in pairs:
        absolute = quote(urljoin(base,url), safe="/:%?&=,+-_.()'~#")
        if urlsplit(absolute).netloc != urlsplit(base).netloc or not absolute.startswith('https://'):
            raise ValueError('Unexpected source host')
        if title:
            yield [title, absolute]


def fetch(url):
    with urlopen(Request(url,headers={'User-Agent':'LawDelta/1.0 (+https://coolcode.ca/lawdelta/)'}),timeout=35) as response:
        return response.read()


def collect(code, read=fetch):
    name, url, minimum = SOURCES[code]
    pages = []
    def page(u):
        raw=read(u)
        pages.append([u,hashlib.sha256(raw).hexdigest()])
        return parse(code,raw)
    first=page(url)
    if code=='nb':
        letters=sorted({label for u,label in first.rows if re.fullmatch('[A-Z]',label) and 'selection='+label in u})
        if len(letters)<22:
            raise ValueError('Incomplete alphabet')
        rows=[]
        for letter in letters:
            if read is fetch:
                time.sleep(.4)
            part=list(titles(code,page(url+'&selection='+letter)))
            if not part:
                raise ValueError('Missing letter '+letter)
            rows.extend(part)
    else:
        rows=list(titles(code,first))
    rows=sorted({tuple(r) for r in rows},key=lambda r:r[0].casefold())
    if len(rows)<minimum or not any('privacy' in title.lower() for title,_ in rows):
        raise ValueError('Incomplete title index')
    return dict(name=name,source=url,checked_at=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                pages=pages,records=[list(r) for r in rows])


def save(code, data, folder=ROOT/'data/provinces'):
    path=folder/(code+'.json')
    if path.exists():
        old=json.loads(path.read_text(encoding='utf-8'))
        if len(data['records'])<.9*len(old['records']):
            raise ValueError('Unexpected drop in title count')
        before=set(map(tuple,old['records']))
        after=set(map(tuple,data['records']))
        data['comparison']=dict(previous=old['checked_at'],added=sorted(after-before),absent=sorted(before-after))
    else:
        data['comparison']=None
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('],["','],\n["')+'\n',encoding='utf-8')
    temp.replace(path)


def refresh():
    # Keep unrelated BC and federal refreshes independent of each provincial site.
    for code in SOURCES:
        try:
            save(code,collect(code))
        except (OSError, ValueError, RuntimeError) as error:
            print(f'::warning::{code.upper()} title refresh failed. Keeping the prior dated index. {error}')


if __name__=='__main__':
    refresh()
