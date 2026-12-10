"""Reviewable browser fallback queue; preparation does not control a browser."""
import sys,json,csv,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from target_agent.fulltext_acquisition import ROOT,BASE,connect,atomic,now

def run():
 c=connect();rows=[dict(r) for r in c.execute('select * from articles')];c.close();jobs=[];seen=set()
 def add(row,kind,url,source):
  if not url or not url.startswith(('http://','https://')) or (row['id'],url) in seen:return
  seen.add((row['id'],url));jobs.append(dict(document_id=row['id'],title=row['title'],doi=row['doi'],pmcid=row['pmcid'],kind=kind,url=url,source=source,status='awaiting_browser_connection'))
 for row in rows:
  p=json.loads(row['payload']);verified=str(p.get('fulltext_status','')).startswith('verified_')
  if not verified:
   if row['status'] in {'identity_mismatch','retracted_excluded'}:continue
   retained={a.get('source_url') for a in p.get('assets',[]) if a.get('kind')=='fulltext_pdf_review_pending'}
   for lead in p.get('discovered_urls',[]):
    if lead.get('url') not in retained:add(row,'fulltext_'+lead.get('format','unknown'),lead.get('url'),lead.get('source'))
   continue
  structure_path=p.get('structure_path');structure=json.loads((ROOT/structure_path).read_text()) if structure_path and (ROOT/structure_path).exists() else {}
  obtained={x.get('source_url') for x in p.get('assets',[])}
  for sup in structure.get('pmc_supplement_links',[]):
   if sup['url'] not in obtained:add(row,'supplement',sup['url'],p.get('asset_page_url'))
  for fig in structure.get('figures',[]):
   for url in fig.get('graphics',[]):
    if url and url.startswith('https://') and url not in obtained:add(row,'figure',url,structure.get('assets_listing_source'))
  if any(a.get('status')=='asset_page_failed' for a in p.get('asset_attempts',[])):
   for a in p['asset_attempts']:add(row,'article_page_for_assets',a.get('url'),'PMC')
 out=ROOT/'output/full_library_acquisition';out.mkdir(exist_ok=True)
 with (out/'browser_queue.jsonl').open('w') as f:
  for j in jobs:f.write(json.dumps(j,ensure_ascii=False)+'\n')
 with (out/'browser_queue.tsv').open('w',newline='') as f:
  w=csv.writer(f,delimiter='\t');w.writerow(['document_id','title','kind','url'])
  for j in jobs:w.writerow([j['document_id'],j['title'],j['kind'],j['url']])
 counts={kind:sum(j['kind']==kind for j in jobs) for kind in sorted({j['kind'] for j in jobs})}
 atomic(out/'browser_queue_summary.json',dict(created_at=now(),jobs=len(jobs),documents=len({j['document_id'] for j in jobs}),kinds=counts,note='Prepared only; browser connection required before batch execution.'))
 print(json.dumps(counts,ensure_ascii=False))
if __name__=='__main__':run()
