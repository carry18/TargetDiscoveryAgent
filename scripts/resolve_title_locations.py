"""Conservative title/year discovery for records lacking DOI and PMCID."""
import sys,json,re,hashlib
from pathlib import Path
from urllib.parse import urlencode
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from target_agent.fulltext_sources import request,norm_doi
from target_agent.fulltext_acquisition import connect,BASE,atomic,now

def run():
 c=connect();rows=[dict(r) for r in c.execute('select * from articles where doi is null and pmcid is null')];c.close();matches={};ambiguous=[];errors=[]
 folder=BASE/'metadata/title_lookup';folder.mkdir(parents=True,exist_ok=True)
 norm=lambda t:re.sub(r'[^\w]','',str(t).casefold())
 for row in rows:
  doc=json.loads(row['payload']).get('document') or {};title=row['title'];year=doc.get('year')
  if len(norm(title))<30:continue
  url='https://api.openalex.org/works?'+urlencode(dict(search=title,per_page=5,select='id,doi,title,publication_year,locations'))
  path=folder/(hashlib.sha256(url.encode()).hexdigest()[:20]+'.json')
  try:
   if path.exists():raw=path.read_bytes()
   else:raw,_,_=request(url,12);path.write_bytes(raw)
   candidates=[r for r in json.loads(raw).get('results',[]) if r.get('doi') and norm(r.get('title'))==norm(title) and year and r.get('publication_year')==int(year)]
   if len(candidates)!=1:
    if candidates:ambiguous.append(row['id'])
    continue
   r=candidates[0];leads=[]
   for loc in r.get('locations',[]):
    if not loc.get('is_oa'):continue
    for key,fmt in [('pdf_url','pdf'),('landing_page_url','html')]:
     if loc.get(key):leads.append(dict(source='openalex_title',url=loc[key],format=fmt,license=loc.get('license')))
   matches[row['id']]=dict(doi=norm_doi(r['doi']),locations=leads,source_url=url,response_sha256=hashlib.sha256(raw).hexdigest(),method='unique_exact_title_and_year',source_work=r['id'])
   print(row['id'],norm_doi(r['doi']),'oa_locations',len(leads),flush=True)
  except Exception as e:errors.append(dict(id=row['id'],error=str(e)[:200]))
 atomic(BASE/'title_locations.json',dict(finished_at=now(),scope=len(rows),matches=matches,ambiguous=ambiguous,errors=errors))
if __name__=='__main__':run()
