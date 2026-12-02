"""Build crawlable federal section comparisons with an interactive edition selector."""
import difflib
from html import escape as h
import json

from federal import LAW, XML
from edition_chart import edition_chart


def date_label(edition):
    if edition['kind'] == 'historical':
        return edition['from'] + ' to ' + edition['through']
    label = 'XML current to ' + edition['current_to']
    return label + (' (revision '+edition['id'].split(':')[1]+')' if ':' in edition['id'] else '')


def source_url(edition, number):
    return edition['source']+'#s-'+number if edition['kind']=='historical' else LAW+'section-'+number+'.html'


def row_text(rows):
    return [text for kind,text in rows]


def build_federal(stage, tool):
    archive = json.loads((stage/'data/federal/privacy-act.json').read_text())
    es, texts = archive['editions'], archive['texts']
    if not (stage/'data/federal/xml'/(archive['xml_checked_sha256']+'.xml.gz')).is_file():
        raise ValueError('Missing federal XML receipt')
    if len({e['id'] for e in es}) != len(es) or any(set(e['sections']) != set(archive['sections']) for e in es):
        raise ValueError('Invalid federal section or edition index')
    latest = next(e for e in es if e['id']==archive['latest_xml_id'])
    base = 'https://coolcode.ca'+tool['url']
    root = stage/'federal/privacy-act'
    root.mkdir(parents=True)
    urls = [base, base+'federal/privacy-act/']
    coverage = (f"{len(archive['sections'])} selected English-language sections in {len(es)} saved editions. "
                f"Historical editions have a Justice Canada date range. The saved XML consolidation is current to {latest['current_to']}. "
                f"XML checked {archive['checked_at'][:10]} (UTC).")
    for n in [None, *archive['sections']]:
        here = './' if n is None else '../'
        assets = '../../' if n is None else '../../../'
        folder = root if n is None else root/('section-'+n)
        folder.mkdir(exist_ok=True)
        url = urls[1]+('section-'+n+'/' if n else '')
        if n:
            urls.append(url)
        prompt = 'Search section number, heading or wording'
        form = f"""<section class="panel panel-body"><h2>Find a federal section</h2><label for="section-query">{prompt}</label>
<input id="section-query" type="search" maxlength="160" placeholder="Try 27, privilege or retention"><p id="hits-status" role="status"></p><ul id="section-links">"""
        for num in archive['sections']:
            heading = texts[latest['sections'][num]][0][1]
            form += f'<li><a href="{here}section-{num}/">Section {num} · {h(heading)}</a></li>'
        form += '</ul></section>'
        detail = ''
        title = 'Compare federal Privacy Act sections across editions'
        introduction = 'Choose a section to read its wording in two Justice Canada editions and see the differences.'
        if n:
            heading = texts[latest['sections'][n]][0][1]
            title = f'Privacy Act section {n} history · {heading}'
            introduction = f"Compare the wording of section {n} in selected editions published by Justice Canada."
            if n == '27':
                before, after = (next(e for e in es if e['id'] == key) for key in ('2019-06-17','2019-06-21'))
            else:
                before, after = next(((a,b) for a,b in reversed(list(zip(es,es[1:]))) if a['sections'][n]!=b['sections'][n]), (es[0],latest))
            def select(id, value):
                opts = ''.join(f'<option value="{h(e["id"])}"'+(' selected' if e['id']==value else '')+'>'+h(date_label(e))+'</option>' for e in es)
                return f'<label>{id.title()} edition<select id="{id}">{opts}</select></label>'
            detail = '<section class="panel panel-body"><h2>Compare editions</h2><div class="toolbar">'+select('earlier',before['id'])+select('later',after['id'])+'</div><p id="edition-warning" role="status"></p>'
            a, b = (row_text(texts[e['sections'][n]]) for e in (before,after))
            changed = a!=b
            detail += '<h3 id="verdict">'+('Section wording changed' if changed else 'Same section wording in both editions')+'</h3><div id="diff">'
            for tag, a1,a2,b1,b2 in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
                if tag in ('replace','delete'):
                    detail += ''.join('<p class="f-remove"><strong>Earlier</strong> '+h(s)+'</p>' for s in a[a1:a2])
                if tag in ('replace','insert'):
                    detail += ''.join('<p class="f-add"><strong>Later</strong> '+h(s)+'</p>' for s in b[b1:b2])
            detail += '</div><div id="sources" class="search-columns">'
            for label, edition in [('Earlier',before),('Later',after)]:
                text = row_text(texts[edition['sections'][n]])
                detail += f'<section><h3>{label} edition</h3><p>{h(date_label(edition))}</p><p><a href="{h(source_url(edition,n))}">Justice Canada · section {n}</a></p><details><summary>Read the full section</summary>'+''.join('<p>'+h(s)+'</p>' for s in text)+'</details></section>'
            detail += '</div><div class="query-examples"><button type="button" id="copy" disabled>Copy comparison link</button><button type="button" id="download" disabled>Download comparison JSON</button></div><p id="action-message" role="status"></p></section>'
        else:
            detail = edition_chart(archive) + f'<section class="panel panel-body"><h2>What changed in section 27?</h2><p>Compare the June 17 and June 21, 2019 consolidations. The later version mentions professional secrecy of advocates and notaries and litigation privilege.</p><a href="{here}section-27/">Read the two versions of section 27</a></section>'
        desc = (f'{heading}. Compare section {n} of Canada’s Privacy Act across dated Justice Canada editions, read the wording and open the original sources.'
                if n else 'See which federal Privacy Act sections changed between saved editions. Explore the wording chart, compare two versions and open the official Justice Canada sources.')
        page = f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{h(title)} · Law Delta</title><meta name="description" content="{h(desc)}"><link rel="canonical" href="{url}">
<meta property="og:title" content="{h(title)}"><meta property="og:description" content="{h(desc)}"><meta property="og:url" content="{url}"><meta property="og:type" content="website">
<link rel="stylesheet" href="{assets}style.css"><script type="module" src="{assets}federal.mjs"></script><script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head>
<body data-tool-id="lawdelta" data-section="{n or ''}" data-root="{assets}"><header><div class="masthead"><a class="brand" href="{assets}">Law Delta</a><nav><a href="{here}">Federal Privacy Act</a> · <a href="https://coolcode.ca/">CoolCode</a></nav></div></header>
<main><h1>{h(title)}</h1><p class="intro">{h(introduction)}</p><p>{h(coverage)}</p>{detail}{form}
<section class="privacy"><div><h2>How to read the dates</h2><p>Archived date ranges describe whole-Act consolidations. A change between two selected texts does not establish when every word came into force. The current-to date comes from the saved XML. A retrieval time records when Law Delta read the source.</p></div>
<div><h2>Official sources</h2><p><a href="{LAW}PITIndex.html">Justice Canada’s complete previous-versions index</a> · <a href="{XML}">Privacy Act XML</a></p><p>English text reproduced from Justice Canada, with spacing normalized. Marginal notes and numbered provisions appear together. Amendment citations, schedules and the remaining sections are available in the official editions. This comparison is an unofficial reading aid.</p></div></section></main></body></html>'''
        (folder/'index.html').write_text(page)
    (stage/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+h(u)+'</loc></url>' for u in urls)+'</urlset>')
