"""Retain real PDF responses for review without promoting their article identity."""
import sys,json,hashlib,concurrent.futures,urllib.request
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from target_agent.fulltext_sources import request,public_url,Redirect
from target_agent.fulltext_acquisition import ROOT,BASE,connect,persist,atomic,now,sha

def one(item):
 ident=item['id'];c=connect();row=dict(c.execute('select * from articles where id=?',(ident,)).fetchone());c.close();r=json.loads(row['payload'])
 try:
  existing=next((a for a in r.get('assets',[]) if a.get('kind')=='fulltext_pdf_review_pending' and a.get('source_url')==item['url']),None)
  if existing and (ROOT/existing['path']).exists() and sha(ROOT/existing['path'])==existing['sha256']:
   return dict(id=ident,status='pdf_retained_review_pending',path=existing['path'])
  out=BASE/'articles'/hashlib.sha256(ident.encode()).hexdigest()[:16]/'candidates';out.mkdir(parents=True,exist_ok=True)
  path=out/(hashlib.sha256(item['url'].encode()).hexdigest()[:16]+'.pdf');part=path.with_suffix('.pdf.part')
  public_url(item['url']);req=urllib.request.Request(item['url'],headers={'User-Agent':'TargetDiscoveryAgent/0.2'})
  try:
   with urllib.request.build_opener(Redirect()).open(req,timeout=25) as response,part.open('wb') as output:
    first=response.read(1024)
    if not first.startswith(b'%PDF-'):raise ValueError('not_pdf_response')
    output.write(first);size=len(first);final=response.url
    while True:
     chunk=response.read(1024*1024)
     if not chunk:break
     size+=len(chunk)
     if size>150_000_000:raise ValueError('candidate_pdf_exceeds_150MB')
     output.write(chunk)
   part.replace(path)
  finally:part.unlink(missing_ok=True)
  a=dict(kind='fulltext_pdf_review_pending',path=str(path.relative_to(ROOT)),sha256=sha(path),source_url=item['url'],final_url=final,identity_status='unverified',reason=item['status'])
  r['assets']=[x for x in r.get('assets',[]) if not (x.get('kind')==a['kind'] and x.get('source_url')==item['url'])]+[a]
  r['candidate_pdf_retained_at']=now();persist(row,r,r['assets']);return dict(id=ident,status='pdf_retained_review_pending',path=a['path'])
 except Exception as e:return dict(id=ident,status='candidate_pdf_fetch_failed',error=str(e)[:200])

def run():
 items=json.loads((ROOT/'output/full_library_acquisition/pdf_responses_pending.json').read_text())
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(one,items))
 atomic(BASE/'candidate_pdf_results.json',dict(finished_at=now(),results=results))
 for r in results:print(json.dumps(r),flush=True)
if __name__=='__main__':run()
