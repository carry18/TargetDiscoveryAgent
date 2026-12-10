"""Bounded LUAD literature discovery. No full-text downloading or scientific scoring."""
import datetime,json,re,sys,subprocess,hashlib
from pathlib import Path
from urllib.parse import urlencode
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from target_agent.evidence_db import EvidenceDB,is_retracted
from target_agent.http import HTTPClient
BASE=Path(__file__).resolve().parents[1]
TOPICS={
 '遗传驱动':'mutation OR fusion OR amplification OR GWAS',
 '耐药机制':'resistance OR bypass OR transformation',
 '功能扰动':'CRISPR OR knockout OR knockdown OR Perturb-seq',
 '单细胞与空间':'single-cell OR single-nucleus OR spatial transcriptomics',
 '免疫微环境':'immune microenvironment OR macrophage OR fibroblast OR immune checkpoint',
 'miRNA':'microRNA OR miRNA',
 'lncRNA':'lncRNA OR long noncoding RNA',
 'circRNA':'circRNA OR circular RNA',
 '临床干预':'clinical trial OR randomized OR phase II OR phase III',
 '递送与安全性':'delivery OR toxicity OR normal tissue OR antisense',
}
class CurlClient:
 def __init__(self, directory): self.directory=directory; directory.mkdir(exist_ok=True)
 def get(self,url):
  raw=subprocess.run(['curl','-fsS','--max-time','18',url],capture_output=True,check=True).stdout
  envelope=dict(url=url,retrieved_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),data=json.loads(raw))
  (self.directory/(hashlib.sha256(url.encode()).hexdigest()+'.json')).write_text(json.dumps(envelope))
  return envelope

def main():
 stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
 out=BASE/'docs'/'luad_expansion'/stamp; out.mkdir(parents=True)
 client=CurlClient(out/'raw'); db=EvidenceDB(BASE/'data/evidence.sqlite3')
 docs={}; searches=[]; excluded=[]; errors=[]
 cutoff=datetime.date.today().isoformat()
 for topic,terms in TOPICS.items():
  if len(errors) >= 2 and not searches: break
  for sort in ['RELEVANCE','CITED desc']:
   topic_query=' OR '.join('TITLE_ABS:"'+term+'"' for term in terms.split(' OR '))
   q=f'TITLE_ABS:"lung adenocarcinoma" AND ({topic_query}) AND FIRST_PDATE:[2000-01-01 TO {cutoff}]'
   if sort == 'CITED desc': q += ' sort_cited:y'
   url='https://www.ebi.ac.uk/europepmc/webservices/rest/search?'+urlencode(dict(query=q,format='json',resultType='core',pageSize=20))
   try:
    env=client.get(url); hits=env['data'].get('resultList',{}).get('result',[])
    searches.append(dict(topic=topic,query=q,sort=sort,url=url,total_hits=env['data'].get('hitCount'),returned=len(hits)))
    for r in hits:
     rid=f"{r.get('source','unknown')}:{r['id']}"
     d=dict(id=rid,title=r.get('title') or '[untitled]',identifiers=dict(source=r.get('source'),accession=r['id'],pmid=r.get('pmid'),pmcid=r.get('pmcid'),doi=r.get('doi')),access_level='abstract' if r.get('abstractText') else 'metadata',retraction_status='unknown',abstract=r.get('abstractText'),year=r.get('pubYear'),journal=r.get('journalInfo',{}),publication_types=r.get('pubTypeList',{}),retrieved_at=env['retrieved_at'],retrieval_url=url)
     if is_retracted(d): excluded.append(dict(id=rid,title=d['title'],topic=topic,reason='retraction')); continue
     if re.match(r'^(correction|erratum|corrigendum|editorial)\b',d['title'],re.I):
      excluded.append(dict(id=rid,title=d['title'],topic=topic,reason='notice_or_editorial')); continue
     key=(r.get('doi') or '').lower().strip() or r.get('pmid') or rid
     if key not in docs: docs[key]=dict(document=d,topics=[],retrievals=[])
     entry=docs[key]
     if topic not in entry['topics']: entry['topics'].append(topic)
     entry['retrievals'].append(dict(topic=topic,sort=sort))
    print(topic,sort,len(hits),flush=True)
   except Exception as e: errors.append(dict(topic=topic,sort=sort,error_type=type(e).__name__)); print(topic,'FAILED',type(e).__name__,flush=True)
 existing=[json.loads(r[0]) for r in db.conn.execute('select payload from documents')]
 ids={d['id'] for d in existing}; dois={(d.get('identifiers',{}).get('doi') or '').lower() for d in existing}; dois.discard('')
 new=[x['document'] for x in docs.values() if x['document']['id'] not in ids and (not x['document']['identifiers'].get('doi') or x['document']['identifiers']['doi'].lower() not in dois)]
 if new: db.ingest(dict(schema_version='1.0',documents=new),origin=str(out))
 counts={t:sum(t in x['topics'] for x in docs.values()) for t in TOPICS}
 result=dict(disease='lung adenocarcinoma',created_at=stamp,cutoff=cutoff,searches=searches,documents=list(docs.values()),excluded=excluded,errors=errors,new_documents=len(new),topic_counts=counts,scientific_review='pending',limitations=['Bounded retrieval, not systematic review; relevance and citation ranking bias.','Topic assignment reflects query membership, not scientific validation.','Explicit retraction metadata screened; linked-notice/publisher retraction audit incomplete.','Reviews retained as contextual leads, not automatically primary target evidence.','No full-text collection or observation extraction in this run.'])
 (out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
 lines=['# 肺腺癌文献覆盖扩展','',f'检索请求：{len(searches)}；去重后线索：{len(docs)}；新增入库：{len(new)}；失败请求：{len(errors)}。','','按主题计数可重叠，仅表示检索命中，非已验证证据。','','|主题|文献线索数|','|---|---|']+[f'|{t}|{n}|' for t,n in counts.items()]
 lines+=['','## 边界与纳入规则','']+['- '+s for s in result['limitations']]+['','## 文献清单','','|标题|年份|主题|来源|','|---|---|---|---|']
 for x in docs.values():
  d=x['document']; pmid=d['identifiers'].get('pmid'); url=f'https://pubmed.ncbi.nlm.nih.gov/{pmid}/' if pmid else d['retrieval_url']
  lines.append(f"|{d['title'].replace('|','/')}|{d.get('year')}|{'、'.join(x['topics'])}|[原始来源]({url})|")
 (out/'REPORT.md').write_text('\n'.join(lines)+'\n'); db.close()
 print(json.dumps(dict(output=str(out),unique=len(docs),new=len(new),excluded=len(excluded),errors=len(errors),topics=counts),ensure_ascii=False),flush=True)
if __name__=='__main__': main()
