const normalized=value=>String(value??'').normalize('NFKC').toLocaleLowerCase('en-CA');
export function searchCatalogue(records,query,kind='all'){
 const terms=normalized(query).trim().split(/\s+/).filter(Boolean);
 if(!terms.length)return [];
 // Prefer the named Act over change tables, incidental mentions and path-only hits.
 // Keep source order for ties. Title relevance says nothing about legal status.
 const phrase=terms.join(' ');
 const hits=[];
 for(const row of records){
  if(kind!=='all'&&row.kind!==kind)continue;
  const title=normalized(row.title).replace(/\s+/g,' ').trim();
  const path=title+' '+normalized(row.location);
  if(!terms.every(t=>path.includes(t)))continue;
  const rank=title===phrase?0:title===phrase+' act'?1:title.startsWith(phrase+' ')?2:title.includes(phrase)?3:
   terms.every(t=>title.includes(t))?4:5;
  hits.push({row,rank});
 }
 return hits.sort((a,b)=>a.rank-b.rank).map(hit=>hit.row);
}
export function searchWatchlist(documents,query){
 const terms=normalized(query).trim().split(/\s+/).filter(Boolean);if(!terms.length)return [];
 return documents.flatMap(doc=>doc.units.filter(u=>terms.every(t=>normalized([u.label,u.heading,u.text].join(' ')).includes(t))).map(unit=>({document:doc.id,title:doc.title,official:doc.official_url,unit})));
}
