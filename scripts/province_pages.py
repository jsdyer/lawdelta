"""Static province guides, source-linked changes and a compact title index."""
import difflib
from html import escape as h
import json
from provinces import SOURCES

SCOPES = {
    'mb':'English links to continuing consolidated statutes in Manitoba Laws.',
    'nb':'Consolidated statute links from the English alphabetical index of New Brunswick Acts and Regulations.',
    'nl':'Statute links from the House of Assembly title index. The index can include older laws.',
    'ns':'PDF links from the Assembly’s consolidated public statutes list. Check repeal notes, asterisks and commencement dates in the index.',
}
BASE='https://coolcode.ca/lawdelta/provinces/'


def anchor(url,label):
    return f'<a href="{h(url)}">{h(label)}</a>'


def marked(a,b):
    words=[a.split(),b.split()]
    sides=[[],[]]
    for op,i,j,k,l in difflib.SequenceMatcher(None,*words,autojunk=False).get_opcodes():
        for n,part in enumerate([words[0][i:j],words[1][k:l]]):
            if not part:
                continue
            text=h(' '.join(part))
            tag=['del','ins'][n]
            sides[n].append(text if op=='equal' else f'<{tag}>{text}</{tag}>')
    return [' '.join(parts) for parts in sides]


def example(row):
    versions=[row['before'],row['after']]
    snippets=marked(*(x[1] for x in versions))
    panes=''
    for (date,_,url),snippet,label in zip(versions,snippets,['Earlier','Later']):
        panes+=f'<div><strong>{label} excerpt</strong><p>{h(date)}</p><blockquote>{snippet}</blockquote>{anchor(url,"Open "+label.lower()+" source")}</div>'
    return f'''<article id="{row['id']}" class="change"><p class="eyebrow">{h(row['law'])}</p>
    <h2>{h(row['title'])}</h2><div class="pair">{panes}</div><p>{h(row['note'])}</p>
    <a href="#{row['id']}">Link to this comparison</a> · <button class="load-example" hidden>Try these words in the comparison editor</button></article>'''


def watch_panel(code,watch,examples):
    # Historical source dates and observed dates must remain visibly distinct.
    if code in {'mb','ns'}:
        historical=[examples[0]['before']]
        if code=='mb':
            historical.append(examples[0]['after'])
    elif code=='nb':
        historical=[['2017 chapter 31, s. 12(a) · amending Act',
                     'for access to a record within 30 business days after receiving the request unless',
                     'https://laws.gnb.ca/en/document/as/2017,%20c.31#se:12']]
    else:
        historical=[['2015 annual statute · s. 16(1)',
                     'not more than 20 business days after receiving it',
                     'https://www.assembly.nl.ca/Legislation/sr/annualstatutes/2015/a01-2.c15.htm'],
                    ['2024 point-in-time copy · s. 16(1)',
                     'not more than 20 business days after receiving it',
                     'https://www.assembly.nl.ca/legislation/sr/pointintime/pitstatutes/pita01-2.20241231.htm']]
    versions=historical+[['First observed '+v['observed'],v['text'],v['url']] for v in watch['versions']]
    if code=='ns':
        versions.append(['2025 replacement Act · s. 20(1)(a), listed for April 1, 2027',*examples[0]['after'][1:]])
    def select(label,chosen):
        options=''.join(f'<option data-url="{h(url)}" data-text="{h(text)}"'+(' selected' if i==chosen else '')+'>'+h(date)+'</option>' for i,(date,text,url) in enumerate(versions))
        return f'<label>{label}<select>{options}</select></label>'
    return f"""<section id="watch" class="change"><p class="eyebrow">WEEKLY EXCERPT CHECK</p>
    <h2>Compare response wording</h2><p>{h(watch['law'])}</p>
    <p>Choose two entries. A dated source describes an edition. An observation records when we saw this phrase. The weekly check follows just the response phrase in the linked consolidation. Other words can change independently.</p>
    <p>Last successful check {h(watch['checked_at'][:10])} · {len(watch['versions'])} distinct observation(s) in sequence · {anchor('../../data/provinces/'+code+'-watch.json','Download observations and source hashes')}</p>
    <div id="versions" hidden><div class="pair">{select('First source',0)}{select('Second source',len(versions)-1)}</div>
    <p id="verdict" role="status"></p><div class="pair" id="sides"></div><a id="pair-link">Link to this pair</a></div>
    <details><summary>All saved phrases and sources</summary><ul>{''.join('<li>'+anchor(url,date)+' · '+h(text)+'</li>' for date,text,url in versions)}</ul></details>
    <p>These are partial quotations. Check exceptions, extensions and commencement in the source. A live consolidation link may now show later wording.</p></section>"""


def build_provinces(stage,licence):
    folder=stage/'provinces'
    folder.mkdir(exist_ok=True)
    def read(name):
        return json.loads((stage/'data'/name).read_text(encoding='utf-8'))
    curated=read('provinces/selected.json')
    reviewed=curated.pop('reviewed')
    changes=read('provinces/changes.json')
    bc=read('catalogue.json')
    groups={'bc':dict(name='British Columbia',kind='Catalogue',date=bc['captured_at'][:10],
                      note='BC Laws titles include regulations, historical editions and change tables. The BC explorer also searches catalogue paths.',
                      records=[[r['title'],r['url']] for r in bc['records']],extra='')}
    for code in SOURCES:
        d=read('provinces/'+code+'.json')
        extra=anchor(d['source'],'Open the provincial index')
        delta=d['comparison']
        if delta is None:
            extra+=' · First saved title list'
        else:
            extra+=f'<details><summary>Title links since {h(delta["previous"][:10])} · {len(delta["added"])} added, {len(delta["absent"])} absent</summary><p>A renamed title or moved link can appear on both lists. An absence alone cannot establish repeal.</p>'
            for key in ['added','absent']:
                if delta[key]:
                    extra+='<h3>'+key.title()+'</h3><ul>'+''.join('<li>'+anchor(u,t)+'</li>' for t,u in delta[key])+'</ul>'
            extra+='</details>'
        groups[code]=dict(name=d['name'],kind='Title index',date=d['checked_at'][:10],note=SCOPES[code],records=d['records'],extra=extra)
    for code,(name,note,records) in curated.items():
        groups[code]=dict(name=name,kind='Selected links',date=reviewed,note=note,records=records,extra='')
    groups=dict(sorted(groups.items(),key=lambda item:item[1]['name']))
    index={code:dict(name=g['name'],kind=g['kind'],records=g['records']) for code,g in groups.items()}
    (folder/'titles.json').write_text(json.dumps(index,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    urls=[]
    for code in ['',*groups]:
        g=groups.get(code)
        prefix='../' if code else './'
        root=prefix+'../'
        dest=folder/code
        dest.mkdir(exist_ok=True)
        url=BASE+(code+'/' if code else '')
        urls.append(url)
        title=g['name']+' legislation' if g else 'Find provincial legislation'
        examples=[r for r in changes if r['code']==code]
        desc=(g['note']+(' Compare selected changes in privacy legislation.' if examples else '')) if g else 'Search provincial legislation titles, open official sources and compare selected privacy and access provisions across dated editions.'
        if g:
            lead=f'''<p class="intro">{h(g['note'])}</p><p>{g['kind']} · {len(g['records']):,} links · checked {g['date']}</p>{g['extra']}'''
            lead+='<p><a href="#finder">Search titles</a> · <a href="#editor">Compare your own sections</a></p>'
            if code=='bc':
                lead+=f'<p>{anchor(root,"Search the BC catalogue and compare four privacy laws")}</p>'
            if code in SOURCES:
                if code=='ns':
                    lead+='<p>The weekly check follows the 1993 Act. The Assembly listed the replacement for April 1, 2027 at review. Check the index for commencement and later changes.</p>'
                lead+=watch_panel(code,read('provinces/'+code+'-watch.json'),examples)
            if examples:
                lead+='<h2>What changed?</h2><p>Selected English excerpts reviewed '+reviewed+'. Highlighting shows differences in these phrases. Open each source for the full provision, exceptions and dates.</p>'+''.join(map(example,examples))
            else:
                picks=g['records'] if g['kind']=='Selected links' else [r for r in g['records'] if 'privacy' in r[0].lower()][:4]
                lead+='<h2>Start with a source</h2><ul>'+''.join('<li>'+anchor(u,t)+'</li>' for t,u in picks)+'</ul>'
        else:
            lead='''<p class="intro">Search titles from five provincial indexes and selected sources for the other five provinces. Open a province to see its coverage, or choose a change below to read the earlier and later words.</p>
            <p><a href="#finder">Search all provinces</a> · <a href="#editor">Compare your own sections</a></p><div class="regions">'''
            for key,item in groups.items():
                lead+=f'''<a href="{key}/"><strong>{h(item['name'])}</strong><span>{item['kind']} · {len(item['records']):,} links</span><small>Checked {item['date']}</small></a>'''
            lead+='</div><h2>Compare response wording</h2><p>Pick two sources for a short access-request excerpt. Weekly checks record when the selected wording changes.</p>'
            lead+=' · '.join(anchor(k+'/#watch',groups[k]['name']) for k in SOURCES)
            lead+='<h2>Read a change</h2><ul><li>'+anchor(root+'#comparison-title','British Columbia · Compare captures of four privacy laws')+'</li>'
            for row in changes:
                lead+='<li>'+anchor(row['code']+'/#'+row['id'],groups[row['code']]['name']+' · '+row['title'])+'</li>'
            lead+='</ul><p>Examples compare selected phrases in one province at a time. The underlying rules, exceptions and commencement dates differ.</p>'
        options=''.join(f'<option value="{k}"'+(' selected' if k==code else '')+'>'+h(v['name'])+'</option>' for k,v in groups.items())
        page=f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{h(title)} · Law Delta</title><meta name="description" content="{h(desc)}"><link rel="canonical" href="{url}">
<meta property="og:title" content="{h(title)}"><meta property="og:url" content="{url}"><meta property="og:description" content="{h(desc)}">
<meta name="theme-color" content="#203c88"><link rel="icon" type="image/svg+xml" href="{root}delta.svg"><link rel="stylesheet" href="{root}style.css"><link rel="stylesheet" href="{root}provinces.css"><script type="module" src="{root}provinces.mjs"></script>
<script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head><body data-tool-id="lawdelta" data-index="{prefix}titles.json" data-base="{prefix}">
<header><div class="masthead"><a class="brand" href="{root}"><img src="{root}delta.svg" width="40" height="40" alt="">Law Delta</a><nav>{anchor(prefix,'All provinces')} · {anchor(root+'federal/privacy-act/','Federal Privacy Act')} · <a href="/">CoolCode</a></nav></div></header>
<main><p class="eyebrow">PROVINCIAL LEGISLATION / LAW DELTA</p><h1>{h(title)}</h1>{lead}
<section class="change" id="finder"><h2>Search provincial titles</h2>
<p>Search words in titles. Results include official guides where marked. A missing title may fall outside the collection. Check the source for amendments, repeals and dates.</p>
<div class="pair"><label>Province<select id="province"><option value="">All provinces</option>{options}</select></label>
<label>Title words<input id="query" type="search" placeholder="Try privacy or residential tenancy"></label></div>
<div id="shortcuts"></div><p class="small">BC entries are unofficial. <a href="#bc-credit">BC source and licence</a></p><p id="count" role="status">Loading titles…</p><ol id="matches"></ol><button id="more" hidden>Show more titles</button></section>
<section class="change" id="editor" tabindex="-1"><h2>Compare two sections from any province</h2>
<p>Open two dated versions at the source. Paste the same provision from each and check its section number, surrounding clauses and commencement notes. The comparison ignores spacing. Your text stays in this tab.</p>
<div class="pair"><label>Earlier wording<textarea id="before" rows="6" autocomplete="off"></textarea></label><label>Later wording<textarea id="after" rows="6" autocomplete="off"></textarea></label></div>
<button id="compare">Compare wording</button> <button id="clear">Clear text</button><p id="message" role="status"></p><div id="difference" class="pair"></div></section>
<h2>Coverage and sources</h2><p>The weekly collection checks the BC catalogue and four additional title indexes in Manitoba, New Brunswick, Newfoundland and Labrador, and Nova Scotia. Each page gives its last successful date. Title counts include separate editions where listed. The remaining five provinces have selected links reviewed {reviewed}.</p>
<p>The worked examples are manually selected excerpts with spacing normalized. They do not track later amendments automatically. This is an unofficial reading aid. Verify the applicable version at the source before making legal decisions.</p><div id="bc-credit">{licence}</div>
<p>{anchor(prefix,'Browse all provinces')} · {anchor(root,'BC search and comparison')} · <a href="https://github.com/jsdyer/lawdelta">Methods and data</a> · <a href="/report/?tool=lawdelta">Report an issue</a></p></main></body></html>'''
        (dest/'index.html').write_text(page,encoding='utf-8')
    sitemap=stage/'sitemap.xml'
    sitemap.write_text(sitemap.read_text().replace('</urlset>',''.join('<url><loc>'+h(u)+'</loc></url>' for u in urls)+'</urlset>'))
