import {searchCatalogue,searchWatchlist} from './search.mjs';
let catalogue;
import {compareUnits,filterUnits,lineDiff,annotationState,unitCSV} from './model.mjs';
import {$,el,link,formatDate,getJSON,capturePath,download,stat,evidence,fail} from './shared.mjs';
let manifest,after,before=null,selected='foippa',visible=[],current=null;let token=0;const cache=new Map();
async function getCapture(path){if(!cache.has(path))cache.set(path,await getJSON(capturePath(path)));return cache.get(path);}
function render(match = null){
 if(!after)return;
 activeMatch = match;
 $('.reader').hidden = !match;
 $('#edition').textContent='Captured '+formatDate(after.captured_at);const all=after.documents.flatMap(d=>compareUnits(before?.documents.find(x=>x.id===d.id),d));const changed=all.filter(u=>['changed','added','removed'].includes(u.state)).length;$('#stats').replaceChildren(stat(after.documents.length,'selected laws'),stat(all.length,'sections & schedules'),stat(before?changed:'Baseline',before?'observed text changes':'no prior version assumed'),stat(manifest.captures.length,'dated captures retained'));$('#baseline').textContent=before?`Comparing text captured ${formatDate(before.captured_at)} → ${formatDate(after.captured_at)}. These observation dates do not establish when a law took effect.`:'First capture baseline. Browse the current captured text; observed changes will appear when a later capture differs. No earlier law has been invented.';$('#documents').replaceChildren();for(const doc of after.documents){const b=el('button');b.type='button';b.setAttribute('aria-pressed',String(doc.id===selected));b.append(el('strong',doc.title),el('small',`${doc.kind} · ${doc.units.length} sections & schedules`));b.addEventListener('click',()=>{selected=doc.id;render();});$('#documents').append(b);}current=after.documents.find(d=>d.id===selected)??after.documents[0];const old=before?.documents.find(d=>d.id===current.id);const units=compareUnits(old,current);visible = match ? units.filter(u=>u.key === match.unit.key) : filterUnits(units,$('#search').value,$('#change-filter').value);$('#doc-head').replaceChildren(el('p','British Columbia / '+current.kind,'eyebrow'),el('h2',current.title),el('p',current.source_metadata.amsincluded??'Source amendment date not supplied in this XML document.','small muted'));$('#unit-count').textContent=`${visible.length} of ${units.length} units shown · ${before?'compared captures':'baseline text'}`;$('#units').replaceChildren();for(const u of visible){const details=el('details',null,'unit'),summary=el('summary');summary.append(document.createTextNode(u.label),el('span',u.heading),el('span',u.state,'badge '+(u.state==='changed'?'amber':u.state==='added'?'green':u.state==='removed'?'red':'')));details.append(summary);const body=el('div');if(u.state==='changed'){const diff=lineDiff(u.before.text,u.after.text),grid=el('div',null,'diff-grid');for(const side of ['before','after']){const pane=el('div',null,'diff-pane');pane.append(el('h4',side==='before'?'Earlier capture · removed lines':'Later capture · added lines'));for(const line of diff)if(side==='before'?line.kind!=='insert':line.kind!=='delete')pane.append(el('div',line.text,'diff-line '+line.kind));grid.append(pane);}body.append(grid);}else body.append(el('div',(u.after??u.before).text,'law-text'));if(u.state==='baseline')body.append(el('p','Baseline text only. There is no earlier captured version to compare.','notice'));details.append(body);$('#units').append(details);}if(!visible.length)$('#units').append(el('p','No units match. Try all sections or clear the search.','empty'));renderEvidence(current);}
function renderEvidence(doc){const box=$('#evidence');box.replaceChildren();const details=el('details');details.append(el('summary','Source evidence & effective-date annotations'));const body=el('div');const source=after.sources.find(s=>s.sha256===doc.raw_sha256);body.append(evidence([['Official document',link('Read on BC Laws',doc.official_url)],['Official XML',link('CiviX document endpoint',doc.source_url)],['Captured XML',source?link('Exact archived source','./data/'+source.archive_path):'Not supplied'],['Retrieved',formatDate(doc.retrieved_at)],['Last-Modified',source?.last_modified??'Not supplied by source'],['Raw SHA-256',doc.raw_sha256],['Normalization','Section numbers and schedule labels identify units. Formatting-only whitespace is ignored.'],['Royal assent',doc.source_metadata.assentedto??'Not supplied'],['Source effective',doc.source_metadata.effective??'Not supplied; not inferred from capture date'],['Licence',link('King’s Printer Licence – British Columbia',doc.licence_url)]]));body.append(el('hr',null,'divider'),el('h3','Document amendment metadata'));if(doc.effective_annotations.length){const list=el('ul',null,'annotation-list');for(const a of doc.effective_annotations){const li=el('li',`${a.effective} · ${a.regulation??'No regulation number'} · ${annotationState(a.effective,after.captured_at)}`);if(a.added)li.append(document.createTextNode(` · source added ${a.added}`));list.append(li);}body.append(list,el('p','These dates are copied from document-level amendment metadata. They are not attributed to individual section changes. Future dates are not evidence that a change is already effective.','notice'));}else body.append(el('p','This XML document provides no regulation amendment effective-date list. No dates have been inferred.','small muted'));details.append(body);box.append(details);}
async function load(){const ticket=++token;const ai=Number($('#after').value),bv=$('#before').value;let bi=bv===''?-1:Number(bv);if(bi>=ai){bi=-1;$('#before').value='';}for(const option of $('#before').options)if(option.value!=='')option.disabled=Number(option.value)>=ai;const [a,b]=await Promise.all([getCapture(manifest.captures[ai].path),bi>=0?getCapture(manifest.captures[bi].path):null]);if(ticket!==token)return;after=a;before=b;render();renderLibrarySearch();}
$('#search').addEventListener('input',()=>render());$('#change-filter').addEventListener('change',()=>render());$('#before').addEventListener('change',()=>load().catch(fail));$('#after').addEventListener('change',()=>load().catch(fail));$('#export').addEventListener('click',()=>current&&download(unitCSV(visible,current.title,before?.captured_at,after.captured_at),'lawdelta-sections.csv'));


// Reading a section leaves both search lists, including expanded batches, in place.
let matches=[], activeMatch=null, revealMatch, previousView;
function closeMatch() {
 if(!activeMatch)return;
 selected=previousView.document;
 $('#search').value=previousView.query;
 $('#change-filter').value=previousView.filter;
 render();
}
function openMatch(index) {
 const row = matches[index];
 if (!row) return;
 if (!activeMatch) previousView={document:selected,query:$('#search').value,filter:$('#change-filter').value};
 selected=row.document;
 $('#search').value=row.unit.label;
 $('#change-filter').value='all';
 render(row);
 const details=$('#units details');
 details.open=true;
 $('#match-place').textContent='Section match '+(index+1)+' of '+matches.length+' · '+row.unit.label;
 $('#prev-match').disabled=index===0;
 $('#next-match').disabled=index===matches.length-1;
 // Keep navigation above the passage in view, even for a long section.
 $('#doc-head').scrollIntoView({block:'start'});
 details.querySelector('summary').focus({preventScroll:true});
}
$('#next-match').addEventListener('click',()=>openMatch(matches.indexOf(activeMatch)+1));
$('#prev-match').addEventListener('click',()=>openMatch(matches.indexOf(activeMatch)-1));
$('#to-results').addEventListener('click',()=>{
 const card=revealMatch(matches.indexOf(activeMatch));
 closeMatch();
 const trigger=card?.querySelector('button')??$('#library-query');
 trigger.scrollIntoView({block:'center'});
 trigger.focus({preventScroll:true});
});
for (const [button,list] of [['#jump-sections','#watch-search-results'],['#jump-titles','#catalogue-results']]){
 $(button).addEventListener('click',()=>{
  const item=$(list).querySelector('a,button');
  item?.scrollIntoView({block:'center'});
  item?.focus({preventScroll:true});
 });
}
$('#reset-query').addEventListener('click',()=>{
 $('#library-query').value='';
 $('#catalogue-kind').value='all';
 renderLibrarySearch();
 $('#library-query').focus();
});

// Quote near the matched word, even when it is several paragraphs into a section.
function excerpt(text,query){
 const quote=el('p',null,'small');
 const words=query.split(/\s+/).filter(Boolean);
 const phrase=[query,...words].find(w=>text.toLowerCase().includes(w.toLowerCase()));
 const index=phrase ? text.toLowerCase().indexOf(phrase.toLowerCase()) : -1;
 const start=Math.max(0,index-72),end=start+240;
 if(index<0)quote.textContent=text.slice(0,end);
 else quote.append((start?'…':'')+text.slice(start,index),el('mark',text.slice(index,index+phrase.length)),text.slice(index+phrase.length,end));
 if(text.length>end)quote.append('…');
 return quote;
}

// Append in batches so every result is reachable even for broad searches.
function listMatches(container, rows, makeCard) {
 container.replaceChildren();
 container.scrollTop=0;
 let shown=0;
 const more=el('button', '', 'button secondary');
 more.type='button';
 function append(focus) {
  more.remove();
  const batch=rows.slice(shown,shown+25).map(makeCard);
  container.append(...batch);
  shown+=batch.length;
  if (shown<rows.length) {
   more.textContent='Show '+Math.min(25,rows.length-shown)+' more ('+shown+' of '+rows.length+')';
   container.append(more);
  }
  if (focus) batch[0]?.querySelector('a,button')?.focus();
 }
 more.addEventListener('click',()=>append(true));
 append(false);
 return index=>{
  if(index<0 || index>=rows.length)return;
  while(shown<=index)append(false);
  return container.children[index];
 };
}

function renderLibrarySearch(){
 const query=$('#library-query').value.trim();
 $('#starter-records').hidden=Boolean(query);
 $('#search-matches').hidden=!query;
 const found=searchCatalogue(catalogue?.records??[],query,$('#catalogue-kind').value);
 const units=searchWatchlist(after?.documents??[],query);
 closeMatch();
 matches=units;
 $('#reset-query').hidden=!query && $('#catalogue-kind').value==='all';
 $('.jump').hidden=!found.length || !units.length;
 $('#jump-titles').textContent='BC Laws titles ('+found.length+') ↓';
 $('#jump-sections').textContent='BC privacy sections ('+units.length+') ↓';
 $('#watch-search-date').textContent=after?'Full text in the selected later capture: '+formatDate(after.captured_at):'Waiting for a capture.';
 if(catalogue){
  const captured=catalogue.records.length.toLocaleString()+' catalogue records captured '+formatDate(catalogue.captured_at)+'. ';
  $('#library-status').textContent=captured+(query?found.length+' catalogue matches, closest titles first. '+(after?units.length+' captured section matches.':'Section search is loading.'):'Search by words in a title or catalogue path.');
 }else if(catalogue===null){
  $('#library-status').textContent='The catalogue could not load. Clear the search for direct BC Laws links or search the captured privacy-law text.';
 }else if(query){
  $('#library-status').textContent='Searching the saved catalogue…';
 }

 // Put the useful list first on narrow screens and in keyboard order.
 const columns=$('#search-matches');
 const first=$(found.length?'#catalogue-results':'#watch-search-results').parentElement;
 if(columns.firstElementChild!==first)columns.prepend(first);
 revealMatch=listMatches($('#watch-search-results'),units,row=>{
  const card=el('article',null,'search-result'),button=el('button',row.unit.label+' · '+row.unit.heading,'button secondary');button.type='button';
  button.addEventListener('click',()=>openMatch(matches.indexOf(row)));
  card.append(el('strong',row.title),button,excerpt(row.unit.text,query));return card;
 });
 listMatches($('#catalogue-results'),found,row=>{const card=el('article',null,'search-result');card.append(link(row.title,row.url),el('p',row.kind+' · '+row.location,'small muted'));return card;});
 if(query&&!units.length)$('#watch-search-results').append(el('p','No text matches in this four-law capture.','small'));
 if(query&&!found.length)$('#catalogue-results').append(el('p','No catalogue matches. Try fewer title words.','small'));
}
for(const button of document.querySelectorAll('[data-example-query]')){
 button.addEventListener('click',()=>{
  const query=$('#library-query');
  query.value=button.dataset.exampleQuery;
  $('#catalogue-kind').value='all';
  renderLibrarySearch();
  query.focus();
 });
 button.disabled=false;
}
$('#library-query').addEventListener('input',renderLibrarySearch);$('#catalogue-kind').addEventListener('change',renderLibrarySearch);
getJSON('./data/catalogue.json').then(data=>{
 catalogue=data;
 renderLibrarySearch();
}).catch(()=>{
 catalogue=null;
 renderLibrarySearch();
});
try{manifest=await getJSON('./data/manifest.json');manifest.captures.forEach((c,i)=>{for(const id of ['before','after']){const o=el('option',formatDate(c.captured_at));o.value=String(i);$('#'+id).append(o);}});$('#after').value=String(manifest.captures.length-1);$('#before').value=manifest.captures.length>1?String(manifest.captures.length-2):'';await load();}catch(error){fail(error);}
