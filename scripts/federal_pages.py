"""Build crawlable federal section comparisons with an interactive edition selector."""
import difflib
from html import escape as h
import json

from federal import LAW, XML, JUSTICE_REPOSITORY
from edition_chart import edition_chart, pair_anchor, when, wording


def date_label(edition):
    if edition['kind'] == 'historical':
        return edition['from'] + ' to ' + edition['through']
    label = 'XML current to ' + edition['current_to']
    return label + (' (revision '+edition['id'].split(':')[1]+')' if ':' in edition['id'] else '')


def source_url(edition, number):
    return edition['source']+'#s-'+number if edition['kind']=='historical' else LAW+'section-'+number+'.html'


def comparison_panel(archive, number, before, after, *, interactive):
    a, b = (wording(archive, edition, number) for edition in (before, after))
    anchor = h(pair_anchor(before, after), quote=True)
    mode = 'edition-default' if interactive else 'edition-alternative'
    panel = [f'<section class="panel panel-body {mode}" id="{anchor}" data-from="{h(before["id"])}" data-to="{h(after["id"])}">']
    if interactive:
        panel.append('<h2>Compare editions</h2><div class="toolbar">')
        for field, selected in [('earlier', before), ('later', after)]:
            panel.append(f'<label>{field.title()} edition<select id="{field}">')
            for edition in archive['editions']:
                option = ' selected' if edition['id'] == selected['id'] else ''
                panel.append(f'<option value="{h(edition["id"])}"{option}>{h(date_label(edition))}</option>')
            panel.append('</select></label>')
        panel.append('</div><p id="edition-warning" role="status"></p>')
    else:
        panel.append(f'<h2>Compare editions</h2><p>{h(when(before))} to {h(when(after))}</p>')
    verdict = 'Section wording changed' if a != b else 'Same section wording in both editions'
    verdict_id, diff_id, sources_id = (' id="verdict"', ' id="diff"', ' id="sources"') if interactive else ('', '', '')
    panel.append(f'<h3{verdict_id}>{verdict}</h3><div{diff_id}>')
    for tag, a1, a2, b1, b2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag in ('replace', 'delete'):
            panel.extend('<p class="f-remove"><strong>Earlier</strong> '+h(s)+'</p>' for s in a[a1:a2])
        if tag in ('replace', 'insert'):
            panel.extend('<p class="f-add"><strong>Later</strong> '+h(s)+'</p>' for s in b[b1:b2])
    panel.append(f'</div><div{sources_id} class="search-columns edition-sources">')
    for label, edition, paragraphs in [('Earlier', before, a), ('Later', after, b)]:
        panel.append(f'<section><h3>{label} edition</h3><p>{h(date_label(edition))}</p>'
                     f'<p><a href="{h(source_url(edition, number))}">Justice Canada · section {number}</a></p>'
                     '<details><summary>Read the full section</summary>')
        panel.extend('<p>'+h(s)+'</p>' for s in paragraphs)
        panel.append('</details></section>')
    panel.append('</div>')
    if interactive:
        panel.append('<div class="query-examples"><button type="button" id="copy" disabled>Copy comparison link</button>'
                     '<button type="button" id="download" disabled>Download comparison JSON</button></div>'
                     '<p id="action-message" role="status"></p>')
    panel.append('</section>')
    return ''.join(panel)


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
    if archive.get('xml_checked_url') == JUSTICE_REPOSITORY:
        coverage += ' The last check used Justice Canada’s public GitHub XML archive.'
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
            # Print the chart's other changed pairs at their own fragment targets.
            panels = [comparison_panel(archive, n, a, b, interactive=False)
                      for a, b in zip(es, es[1:])
                      if (a, b) != (before, after) and wording(archive, a, n) != wording(archive, b, n)]
            panels.append(comparison_panel(archive, n, before, after, interactive=True))
            detail = ''.join(panels)
        else:
            detail = edition_chart(archive) + f'<section class="panel panel-body"><h2>What changed in section 27?</h2><p>Compare the June 17 and June 21, 2019 consolidations. The later version mentions professional secrecy of advocates and notaries and litigation privilege.</p><a href="{here}section-27/">Read the two versions of section 27</a></section>'
        if n in (None, '27', '72'):
            trails = {
                '27': ('49', 'Parliament replaced the heading and section on privilege. Look for the references to professional secrecy and litigation privilege.'),
                '72': ('55', 'Parliament revised the annual reporting provisions. Read both parts of the amendment, including the added subsection.'),
            }
            detail += '<section class="panel panel-body"><h2>Follow the 2019 amendment</h2>'
            for number, (amending, note) in trails.items():
                if n is not None and n != number:
                    continue
                detail += (f'<p><a href="{here}section-{number}/">Privacy Act section {number}</a> · '
                           f'<a href="https://laws.justice.gc.ca/eng/AnnualStatutes/2019_18/page-8.html">S.C. 2019, chapter 18, section {amending}</a>. '
                           f'{note} <a href="{LAW}section-{number}.html">Check the current section and its amendment notes</a>.</p>')
            detail += ('<p>For the published Act, open <a href="https://gazette.gc.ca/rp-pr/p3/2019/index-eng.html">Canada Gazette, Part III, volume 42</a>, '
                       'number 1, chapter 18 (<a href="https://gazette.gc.ca/rp-pr/p3/2019/g3-04201.pdf">collected Acts, PDF, 16 MB</a>). '
                       'These links explain the 2019 changes only. For another date pair, check the amendment notes and commencement provisions. '
                       'The Gazette publication date, royal assent and the effective date can differ.</p></section>')
        desc = (f'{heading}. Compare section {n} of Canada’s Privacy Act across dated Justice Canada editions, read the wording and open the original sources.'
                if n else 'See which federal Privacy Act sections changed between saved editions. Explore the wording chart, compare two versions and open the official Justice Canada sources.')
        page = f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{h(title)} · Law Delta</title><meta name="description" content="{h(desc)}"><link rel="canonical" href="{url}">
<meta property="og:title" content="{h(title)}"><meta property="og:description" content="{h(desc)}"><meta property="og:url" content="{url}"><meta property="og:type" content="website">
<meta name="theme-color" content="#203c88"><link rel="icon" type="image/svg+xml" href="{assets}delta.svg"><link rel="stylesheet" href="{assets}style.css"><script type="module" src="{assets}federal.mjs"></script><script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head>
<body data-tool-id="lawdelta" data-section="{n or ''}" data-root="{assets}"><header><div class="masthead"><a class="brand" href="{assets}"><img src="{assets}delta.svg" width="40" height="40" alt="">Law Delta</a><nav><a href="{here}">Federal Privacy Act</a> · <a href="https://coolcode.ca/">CoolCode</a></nav></div></header>
<main><h1>{h(title)}</h1><p class="intro">{h(introduction)}</p><p>{h(coverage)}</p>{detail}{form}
<section class="privacy"><div><h2>How to read the dates</h2><p>Archived date ranges describe whole-Act consolidations. A change between two selected texts does not establish when every word came into force. The current-to date comes from the saved XML. A retrieval time records when Law Delta read the source.</p></div>
<div><h2>Official sources</h2><p><a href="{LAW}PITIndex.html">Justice Canada’s complete previous-versions index</a> · <a href="{XML}">Privacy Act XML</a></p><p>English text reproduced from Justice Canada, with spacing normalized. Marginal notes and numbered provisions appear together. Amendment citations, schedules and the remaining sections are available in the official editions. This comparison is an unofficial reading aid.</p></div></section></main></body></html>'''
        (folder/'index.html').write_text(page)
    (stage/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+h(u)+'</loc></url>' for u in urls)+'</urlset>')
