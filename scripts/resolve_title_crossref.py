"""Exact title/year Crossref fallback after rate-limited title discovery."""
import sys,json,re,hashlib
from pathlib import Path
from urllib.parse import urlencode
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from target_agent.fulltext_sources import request,norm_doi
from target_agent.fulltext_acquisition import connect,BASE,atomic,now

def run():
 path=BASE/'title_locations.json';result=json.loads(path.read_text()) if path.exists() else dict(matches={},errors=[])
 c=connect();rows=[dict(r) for r in c.execute('select * from articles where doi is null and pmcid is null')];c.close()
 folder=BASE/'metadata/title_lookup';folder.mkdir(exist_ok=True);norm=lambda t:re.sub(r'[^\w]','',str(t).casefold())
 for row in rows:
  if row['id'] in result['matches'] or len(norm(row['title']))<30:continue
  doc=json.loads(row['payload']).get('document') or {};year=doc.get('year')
  url='https://api.crossref.org/works?'+urlencode({'query.title':row['title'],'rows':3,'select':'DOI,title,published,link'})
  cache=folder/('crossref-'+hashlib.sha256(url.encode()).hexdigest()[:20]+'.json')
  try:
   if cache.exists():raw=cache.read_bytes()
   else:raw,_,_=request(url,12);cache.write_bytes(raw)
   items=json.loads(raw).get('message',{}).get('items',[])
   candidates=[r for r in items if r.get('DOI') and r.get('title') and norm(r['title'][0])==norm(row['title']) and year and r.get('published',{}).get('date-parts',[[None]])[0][0]==int(year)]
   if len(candidates)!=1:continue
   r=candidates[0];leads=[dict(source='crossref_title',url=x['URL'],format='pdf' if x.get('content-type')=='application/pdf' else 'html',access='not_verified') for x in r.get('link',[]) if x.get('URL')]
   result['matches'][row['id']]=dict(doi=norm_doi(r['DOI']),locations=leads,source_url=url,response_sha256=hashlib.sha256(raw).hexdigest(),method='unique_exact_title_and_year_crossref')
   print(row['id'],r['DOI'],'links',len(leads),flush=True)
  except Exception as e:result['errors'].append(dict(id=row['id'],provider='crossref',error=str(e)[:200]))
 result['crossref_finished_at']=now();atomic(path,result)
if __name__=='__main__':run()
