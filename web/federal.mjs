import {lineDiff} from './model.mjs';

export function matchedSections(archive, query) {
  const words = query.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const number = /^(?:section\s+)?(\d+)$/i.exec(query.trim());
  if (number) return archive.sections.filter(n => n === number[1]);
  return archive.sections.filter(n => archive.editions.some(edition => {
    const text = ['section ' + n, ...archive.texts[edition.sections[n]].map(row => row[1])].join(' ').toLowerCase();
    return words.every(word => text.includes(word));
  }));
}

export function sourceFor(edition, n) {
  return edition.kind === 'historical' ? edition.source + '#s-' + n : 'https://laws-lois.justice.gc.ca/eng/acts/P-21/section-' + n + '.html';
}

export function compare(archive, n, earlier, later) {
  const a = archive.editions.find(e => e.id === earlier);
  const b = archive.editions.find(e => e.id === later);
  if (!a || !b || archive.editions.indexOf(a) > archive.editions.indexOf(b)) throw Error('Choose an earlier edition followed by the same or a later edition.');
  const view = e => ({edition:e.id, from:e.from, through:e.through, current_to:e.current_to,
    retrieved_at:e.retrieved_at, source_document:e.source, section_source:sourceFor(e,n), source_sha256:e.sha256,
    act_last_amended:e.act_last_amended, section_last_amended:e.section_last_amended?.[n],
    paragraphs:archive.texts[e.sections[n]]});
  const before = view(a), after = view(b);
  const wording = s => s.paragraphs.map(row => row[1]).join('\n');
  return {law:'Privacy Act, R.S.C., 1985, c. P-21', language:'English', section:n, earlier:before, later:after,
    changes:lineDiff(wording(before),wording(after)).filter(row => row.kind !== 'same')};
}

if (typeof document !== 'undefined') {
  const $ = selector => document.querySelector(selector);
  const number = document.body.dataset.section;
  function el(tag, text) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function sourcePanel(label, ed) {
    const panel = el('section');
    const range = ed.current_to ? 'XML consolidation current to ' + ed.current_to : 'Official version from ' + ed.from + ' to ' + ed.through;
    panel.append(el('h3', label + ' edition'), el('p', range));
    if (ed.current_to && ed.section_last_amended) panel.append(el('p', 'Section last amended in XML metadata: ' + ed.section_last_amended + '.'));
    const p = el('p'), link = el('a', ed.current_to ? 'Open the live official section' : 'Open this archived section on Justice Laws');
    link.href = ed.section_source;
    p.append(link);
    if (ed.current_to) {
      const xml = el('a', 'Official XML');
      xml.href = ed.source_document;
      p.append(' · ', xml);
    }
    const details = el('details');
    details.append(el('summary','Read the full section'));
    for (const [kind, text] of ed.paragraphs) details.append(el(kind === 'note' ? 'h4' : 'p', text));
    const receipt = el('details');
    receipt.append(el('summary', 'Source receipt'), el('p', 'Retrieved ' + ed.retrieved_at), el('p', 'SHA-256 of source document: ' + ed.source_sha256));
    if (ed.current_to) {
      const saved = el('a','Download the saved source XML (.gz)');
      saved.href = document.body.dataset.root + 'data/federal/xml/' + ed.source_sha256 + '.xml.gz';
      receipt.append(saved);
    }
    panel.append(p, details, receipt);
    return panel;
  }
  async function init() {
    const res = await fetch(document.body.dataset.root + 'data/federal/privacy-act.json');
    if (!res.ok) throw Error('The saved federal edition index could not be loaded. Use the printed comparison or the official sources.');
    const archive = await res.json();
    const links = [...$('#section-links').children];
    $('#section-query').oninput = () => {
      const matches = matchedSections(archive, $('#section-query').value);
      links.forEach((node,i) => {node.hidden = !matches.includes(archive.sections[i]);});
      $('#hits-status').textContent = matches.length ? matches.length+' matching sections.' : 'No match in these saved sections. Try a shorter phrase or open Justice Canada’s full Act.';
    };
    // A visitor can type while the saved edition index is downloading.
    $('#section-query').oninput();
    if (!number) return;
    let record;
    const earlier = $('#earlier'), later = $('#later');
    const panels = [...document.querySelectorAll('.edition-alternative, .edition-default')];
    const defaultPanel = document.querySelector('.edition-default');
    function update(changeUrl) {
      $('#action-message').textContent = '';
      try {
        record = compare(archive, number, earlier.value, later.value);
        $('#edition-warning').textContent = '';
        $('#diff').replaceChildren();
        $('#sources').replaceChildren(sourcePanel('Earlier', record.earlier), sourcePanel('Later', record.later));
        $('#verdict').textContent = record.changes.length ? 'Section wording changed' : 'Same section wording in both editions';
        for (const change of record.changes) {
          const row = el('p'), deleted = change.kind === 'delete';
          row.className = deleted ? 'f-remove' : 'f-add';
          row.append(el('strong', deleted ? 'Earlier' : 'Later'), ' ', change.text);
          $('#diff').append(row);
        }
        $('#copy').disabled = $('#download').disabled = false;
        if (changeUrl) history.replaceState(null, '', selectionUrl());
      } catch (error) {
        record = null;
        $('#edition-warning').textContent = error.message;
        $('#verdict').textContent = '';
        $('#diff').replaceChildren(); $('#sources').replaceChildren();
        $('#copy').disabled = $('#download').disabled = true;
      }
    }
    function selectionUrl() {
      const url = new URL(location.href);
      url.searchParams.set('from', earlier.value);
      url.searchParams.set('to', later.value);
      const panel = panels.find(p => p.dataset.from === earlier.value && p.dataset.to === later.value);
      url.hash = panel?.id || '';
      return url;
    }
    function readLocation() {
      const url = new URL(location.href);
      const panel = panels.find(p => '#' + p.id === url.hash) || defaultPanel;
      earlier.value = url.searchParams.get('from') ?? panel.dataset.from;
      later.value = url.searchParams.get('to') ?? panel.dataset.to;
      update(false);
    }
    window.addEventListener('hashchange', readLocation);
    earlier.onchange = later.onchange = () => update(true);
    $('#copy').onclick = async () => {
      if (!record) return;
      const url = selectionUrl();
      try { await navigator.clipboard.writeText(url.href); $('#action-message').textContent = 'Comparison link copied.'; }
      catch { history.replaceState(null,'',url); $('#action-message').textContent = 'Copy the comparison link from the address bar.'; }
    };
    $('#download').onclick = () => {
      if (!record) return;
      const link = el('a');
      link.href = URL.createObjectURL(new Blob([JSON.stringify(record,null,2)],{type:'application/json'}));
      link.download = 'privacy-act-section-'+number+'-'+earlier.value+'-'+later.value+'.json';
      link.click(); setTimeout(() => URL.revokeObjectURL(link.href),1000);
    };
    readLocation();
    document.body.classList.add('edition-interactive');
  }
  init().catch(error => { $('#hits-status').textContent = error.message; });
}
