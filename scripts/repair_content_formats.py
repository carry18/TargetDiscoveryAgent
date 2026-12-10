"""Retry only failed responses whose actual type contradicted the source's hint."""
import concurrent.futures,json,sys
from pathlib import Path
from urllib.parse import urlparse
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from target_agent.fulltext_acquisition import connect,acquire,summary,BASE,atomic,now

def run():
 c=connect();rows=[dict(r) for r in c.execute('select * from articles')];c.close();jobs=[]
 for row in rows:
  p=json.loads(row['payload'])
  if str(p.get('fulltext_status','')).startswith('verified_') or row['status'] in {'identity_mismatch','retracted_excluded'}:continue
  leads=[];seen=set()
  for a in p.get('attempts',[]):
   u=a.get('final_url') or a.get('url','');ct=str(a.get('content_type','')).lower();hint=a.get('format')
   if a.get('http_status')!=200 or u in seen:continue
   if hint!='pdf' and ('application/pdf' in ct or urlparse(u).path.lower().endswith(('.pdf','/_pdf'))):fmt='pdf'
   elif hint not in {'xml','bioc'} and 'xml' in ct:fmt='html'
   else:continue
   leads.append(dict(source='response_format_retry',url=u,format=fmt));seen.add(u)
  if leads:jobs.append((row,leads))
 print('Format-repair scope:',len(jobs),flush=True);results=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
  futures={pool.submit(acquire,r,locations=leads):r['id'] for r,leads in jobs}
  for f in concurrent.futures.as_completed(futures):
   try:status=f.result()
   except Exception as e:status='worker_error:'+str(e)[:200]
   results.append(dict(id=futures[f],status=status));print(futures[f],status,flush=True);summary()
 atomic(BASE/'format_repair_results.json',dict(finished_at=now(),scope=len(jobs),results=results))
if __name__=='__main__':run()
