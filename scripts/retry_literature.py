"""Resume only missing pages of the saved retrieval batch, with durable per-query checkpoints."""
import concurrent.futures,datetime,hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from target_agent.evidence_db import is_retracted
from iterative_literature import key
from urllib.parse import urlencode
BASE=ROOT/'docs/retrieval_optimization/20261125T065228Z';OUT=BASE/'retry';(OUT/'raw').mkdir(parents=True,exist_ok=True)
queries=json.loads((BASE/'queries.json').read_text())
def process(q):
 name=q['cancer']+'-'+q['family'];checkpoint=OUT/(name+'.json')
 if checkpoint.exists():return json.loads(checkpoint.read_text())
 pages=list(q['pages']);cursor='*'
 if pages:
  previous=json.loads((BASE/pages[-1]['file']).read_text());cursor=previous.get('nextCursorMark')
 result=dict(cancer=q['cancer'],family=q['family'],query=q['query'],pages=[],error=None)
 for page in range(len(pages),2):
  if not cursor:break
  url='https://www.ebi.ac.uk/europepmc/webservices/rest/search?'+urlencode(dict(query=q['query'],format='json',resultType='core',pageSize=100,cursorMark=cursor))
  try:
   response=subprocess.run(['curl','-fsS','--max-time','15',url],capture_output=True,check=True).stdout;d=json.loads(response)
   f=OUT/'raw'/f'{name}-{page}.json';f.write_bytes(response)
   result['pages'].append(dict(file=str(f.relative_to(BASE)),url=url,sha256=hashlib.sha256(response).hexdigest(),returned=len(d.get('resultList',{}).get('result',[]))))
   nxt=d.get('nextCursorMark')
   if not nxt or nxt==cursor:break
   cursor=nxt
  except Exception as e:result['error']=type(e).__name__;break
 checkpoint.write_text(json.dumps(result,ensure_ascii=False,indent=2));print(name,sum(p['returned'] for p in result['pages']),result['error'] or 'OK',flush=True);return result
failed=[q for q in queries if q['error']];failed.sort(key=lambda q:(q['family']!='baseline',q['cancer']))
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(process,failed))
docs=json.loads((BASE/'documents.json').read_text());merged={key(x['document']):x for x in docs};before=set(merged);excluded=[]
for q in results:
 for p in q['pages']:
  for a in json.loads((BASE/p['file']).read_text()).get('resultList',{}).get('result',[]):
   d=dict(id=f"{a.get('source','unknown')}:{a['id']}",title=a.get('title',''),identifiers=dict(doi=a.get('doi'),pmid=a.get('pmid'),pmcid=a.get('pmcid')),abstract=a.get('abstractText'),publication_types=a.get('pubTypeList',{}),year=a.get('pubYear'),retraction_status='unknown',scientific_review='pending',provider='Europe PMC')
   if is_retracted(d):excluded.append(d);continue
   k=key(d)
   if k not in merged:merged[k]=dict(document=d,memberships=[],status='pending_retraction_and_relevance_review')
   member=dict(cancer=q['cancer'],family=q['family'])
   if member not in merged[k]['memberships']:merged[k]['memberships'].append(member)
summary=dict(queries_retried=len(results),queries_returning_new_pages=sum(bool(q['pages']) for q in results),additional_unique=len(set(merged)-before),combined_unique=len(merged),explicit_retraction_hits=len(excluded),failed_again=sum(bool(q['error']) for q in results),active_library_modified=False)
for name,obj in [('results.json',results),('combined_documents.json',list(merged.values())),('excluded.json',excluded),('summary.json',summary)]:
 (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2))
(OUT/'REPORT.md').write_text('# 失败查询续检\n\n'+json.dumps(summary,ensure_ascii=False,indent=2)+'\n\n只恢复原查询缺失页；所有线索仍待审核。逐查询检查点保留，可继续恢复。网络失败不解释为无文献。\n')
print(json.dumps(summary,ensure_ascii=False),flush=True)
