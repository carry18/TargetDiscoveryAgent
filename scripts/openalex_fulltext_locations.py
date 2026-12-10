"""Bulk discovery of legal OA locations, DOI-verified, with raw response snapshots."""
import sys,json,hashlib
from pathlib import Path
from urllib.parse import urlencode
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from target_agent.fulltext_acquisition import connect,BASE,atomic,now
from target_agent.fulltext_sources import request,norm_doi

def run():
 c=connect();dois=sorted({norm_doi(r[0]) for r in c.execute('select doi from articles where doi is not null')});c.close();locations={};failures=[]
 folder=BASE/'metadata/openalex';folder.mkdir(parents=True,exist_ok=True)
 for start in range(0,len(dois),40):
  batch=dois[start:start+40]
  url='https://api.openalex.org/works?'+urlencode({'filter':'doi:'+'|'.join('https://doi.org/'+d for d in batch),'per-page':50,'select':'id,doi,title,open_access,locations'})
  path=folder/(hashlib.sha256(url.encode()).hexdigest()[:20]+'.json')
  try:
   if path.exists():raw=path.read_bytes()
   else:raw,_,_=request(url,15);path.write_bytes(raw)
   data=json.loads(raw)
   for record in data.get('results',[]):
    doi=norm_doi(record.get('doi'))
    if doi not in batch:continue
    found=[]
    for loc in record.get('locations',[]):
     if not loc.get('is_oa'):continue
     for key,fmt in [('pdf_url','pdf'),('landing_page_url','html')]:
      if loc.get(key):found.append(dict(source='openalex',url=loc[key],format=fmt,license=loc.get('license'),version=loc.get('version')))
    locations[doi]=found
   print('batch',start,'matched',len(data.get('results',[])),'with_oa',sum(bool(v) for v in locations.values()),flush=True)
  except Exception as e:failures.append(dict(start=start,error=str(e)[:200]));print('failed',start,str(e)[:150],flush=True)
  atomic(BASE/'openalex_locations.json',dict(updated_at=now(),dois=len(dois),locations=locations,failed_batches=failures))
if __name__=='__main__':run()
