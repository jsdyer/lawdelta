import {lineDiff} from './model.mjs';
const $=id=>document.getElementById(id);
function node(tag,text) {
  const n=document.createElement(tag);
  n.textContent=text;
  return n;
}
const normalize=s=>s.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
let rows=[],limit=30;
function search() {
  const q=normalize($('query').value), terms=q.split(' ');
  const selected=$('province').value;
  const matches=rows.filter(r=>(!selected||r.code===selected)&&terms.every(t=>r.key.includes(t)));
  const score=r=>r.key===q?0:r.key.startsWith(q)?1:2;
  matches.sort((a,b)=>score(a)-score(b)||a.key.localeCompare(b.key));
  $('count').textContent=matches.length.toLocaleString()+' matching links · showing '+Math.min(limit,matches.length);
  $('matches').replaceChildren();
  for (const r of matches.slice(0,limit)) {
    const li=document.createElement('li'), a=node('a',r.title);
    a.href=r.url;
    const meta=document.createElement('small'), province=node('a',r.name);
    province.href=document.body.dataset.base+r.code+'/';
    meta.append(province,' · '+r.kind);
    li.append(a,meta);
    $('matches').append(li);
  }
  $('more').hidden=matches.length<=limit;
}
function restart(){limit=30;search();}
function compare() {
  const values=['before','after'].map(id=>$(id).value.trim());
  $('difference').replaceChildren();
  if (values.some(v=>!v)) {
    $('message').textContent='Enter wording on both sides.';
    return;
  }
  const words=values.map(v=>v.split(/\s+/));
  if (words[0].length*words[1].length>120000) {
    $('message').textContent='Select a shorter passage on each side for a precise word comparison.';
    return;
  }
  const edits=lineDiff(...words.map(w=>w.join('\n')));
  $('message').textContent=edits.every(e=>e.kind==='same')?'Same words after spacing is normalized.':'Earlier-only words are struck through. Later-only words are underlined.';
  for (const [label,exclude,tag] of [['Earlier','insert','del'],['Later','delete','ins']]) {
    const pane=node('div',''), p=node('p','');
    p.className='words';
    for (const edit of edits) if (edit.kind!==exclude) p.append(edit.kind==='same'?edit.text:node(tag,edit.text),' ');
    pane.append(node('strong',label),p);
    $('difference').append(pane);
  }
}
$('compare').onclick=compare;
$('clear').onclick=()=>{
  $('before').value=$('after').value=$('message').textContent='';
  $('difference').replaceChildren();
  $('before').focus();
};
for (const id of ['before','after']) $(id).oninput=()=>{$('message').textContent='';$('difference').replaceChildren();};
for (const button of document.querySelectorAll('.load-example')) {
  button.hidden=false;
  button.onclick=()=>{
    const excerpts=button.closest('article').querySelectorAll('blockquote');
    $('before').value=excerpts[0].textContent;
    $('after').value=excerpts[1].textContent;
    compare();
    $('editor').focus();
    $('editor').scrollIntoView();
  };
}
try {
  const response=await fetch(document.body.dataset.index);
  if (!response.ok) throw Error();
  const data=await response.json();
  for (const [code,g] of Object.entries(data)) {
    for (const [title,url] of g.records) rows.push({code,name:g.name,kind:g.kind,title,url,key:normalize(title)});
  }
  $('query').oninput=$('province').onchange=restart;
  $('more').onclick=()=>{limit+=30;search();};
  for (const q of ['Privacy','Access to information','Tenan','Health','Education','']) {
    const b=node('button',q==='Tenan'?'Tenancy and tenants':q||'All titles');
    b.onclick=()=>{$('query').value=q;restart();};
    $('shortcuts').append(b);
  }
  search();
} catch {
  $('count').textContent='The title index could not load. Use the source links above or reload.';
}

if ($('versions')) {
  const selects=[...$('versions').querySelectorAll('select')];
  const selected=new URLSearchParams(location.search);
  function drawPair() {
    const options=selects.map(s=>s.selectedOptions[0]);
    const edits=lineDiff(...options.map(o=>o.dataset.text.split(/\s+/).join('\n')));
    $('verdict').textContent=edits.every(e=>e.kind==='same')
      ?'The selected phrases match. Other parts of the law can differ.'
      :'The phrases differ. Strikethrough marks words unique to the first passage at that point. Underlining marks the replacement.';
    $('sides').replaceChildren();
    options.forEach((o,i)=>{
      const pane=node('div',''), p=node('p',''), a=node('a','Open source');
      a.href=o.dataset.url;
      p.className='words';
      for (const edit of edits) if (edit.kind!==(i?'delete':'insert')) p.append(edit.kind==='same'?edit.text:node(i?'ins':'del',edit.text),' ');
      pane.append(node('strong',o.textContent),p,a);
      $('sides').append(pane);
    });
    $('pair-link').href='?'+new URLSearchParams({first:options[0].value,second:options[1].value})+'#watch';
  }
  selects.forEach((s,i)=>{
    const desired=selected.get(i?'second':'first');
    if ([...s.options].some(o=>o.value===desired)) s.value=desired;
    s.onchange=()=>{drawPair();history.replaceState(null,'',$('pair-link').href);};
  });
  drawPair();
  $('versions').hidden=false;
  if (location.hash && document.getElementById(location.hash.slice(1))) document.getElementById(location.hash.slice(1)).scrollIntoView();
}
