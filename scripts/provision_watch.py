"""Watch short English response-period excerpts, retaining distinct observations."""
from datetime import datetime, timezone
from html.parser import HTMLParser
import hashlib, json, re
from provinces import ROOT, fetch, clean

# Match the surrounding clause as well as the excerpt. A structure change
# needs review instead of silently capturing a different occurrence.
WATCH = {
 'mb': ('Freedom of Information and Protection of Privacy Act · s. 11(1)',
        'https://web2.gov.mb.ca/laws/statutes/ccsm/f175.php#11',
        r'11\s*\(1\)\s*The head of a public body shall make every reasonable effort to respond to a request (in writing within [^.;]{1,60} after receiving it unless)'),
 'nb': ('Right to Information and Protection of Privacy Act · s. 11(1)',
        'https://laws.gnb.ca/en/document/cs/R-10.6#se:11-ss:1',
        r'11\s*\(1\)\s*The head of a public body shall respond in writing to a request (for access to a record within [^.;]{1,60} after receiving the request unless)'),
 'nl': ('Access to Information and Protection of Privacy Act, 2015 · s. 16(1)',
        'https://www.assembly.nl.ca/Legislation/sr/statutes/a01-2.htm',
        r'16\.\s*\(1\)\s*The head of a public body shall respond [^.]{1,140}?(not more than [^.;]{1,60} after receiving it), unless'),
 'ns': ('Freedom of Information and Protection of Privacy Act · 1993 Act, s. 7(2)',
        'https://nslegislature.ca/sites/default/files/legc/statutes%20HTML/freedom%20of%20information%20and%20protection%20of%20privacy.htm',
        r'\(2\)\s*The head of the public body shall respond in writing to the applicant (within [^.;]{1,60} after the application is received) and the applicant')
}


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts=[]
    def handle_data(self,text):
        self.parts.append(text)


def extract(code,raw):
    parser=Text()
    parser.feed(raw.decode('latin1'))
    found=re.findall(WATCH[code][2],clean(' '.join(parser.parts)),re.I)
    if len(found)!=1 or not found[0].isascii() or 'day' not in found[0].lower():
        raise ValueError('Response clause needs manual review')
    return found[0]


def capture(code,read=fetch,folder=ROOT/'data/provinces'):
    law,url,_=WATCH[code]
    raw=read(url.split('#')[0])
    text=extract(code,raw)
    now=datetime.now(timezone.utc).isoformat(timespec='seconds')
    sha=hashlib.sha256(raw).hexdigest()
    path=folder/(code+'-watch.json')
    versions=json.loads(path.read_text())['versions'] if path.exists() else []
    if not versions or versions[-1]['text']!=text or versions[-1]['url']!=url:
        versions.append(dict(observed=now,text=text,url=url,sha256=sha))
    data=dict(law=law,checked_at=now,checked_sha256=sha,versions=versions)
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    temp.replace(path)


def refresh():
    for code in WATCH:
        try:
            capture(code)
        except (OSError, ValueError, RuntimeError) as error:
            print(f'::warning::{code.upper()} excerpt check failed. Keeping prior observations. {error}')


if __name__=='__main__':
    refresh()
