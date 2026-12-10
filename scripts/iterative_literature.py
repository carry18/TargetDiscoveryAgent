"""Versioned, paginated discovery and retrieval evaluation; never promotes unreviewed evidence."""
import concurrent.futures,datetime,hashlib,json,re,subprocess,sys,csv,random
from pathlib import Path
from urllib.parse import urlencode
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from target_agent.evidence_db import is_retracted
CANCERS={'pan_cancer':'pan-cancer OR pancancer','breast':'breast cancer OR mammary carcinoma','colorectal':'colorectal cancer OR colon cancer','liver':'hepatocellular carcinoma OR liver cancer','pancreatic':'pancreatic cancer OR pancreatic ductal adenocarcinoma','ovarian':'ovarian cancer OR ovarian carcinoma','prostate':'prostate cancer OR prostatic carcinoma','melanoma':'melanoma','glioma':'glioblastoma OR glioma','hematologic':'leukemia OR leukaemia OR lymphoma OR myeloma','gastric':'gastric cancer OR esophageal cancer','renal_bladder':'renal cell carcinoma OR bladder cancer','head_neck_cervical':'head and neck cancer OR cervical cancer'}
FAMILIES={'baseline':'therapeutic target OR CRISPR screen OR synthetic lethality OR noncoding RNA','expanded_function':'dependency OR essentiality OR loss of function OR gain of function OR rescue OR drug resistance OR genome-wide screen OR driver mutation','expanded_rna':'lncRNA OR microRNA OR circRNA OR antisense oligonucleotide OR RNA interference OR CRISPRi OR CRISPRa'}
def field(terms):return '('+' OR '.join('TITLE_ABS:"'+s+'"' for s in terms.split(' OR '))+')'
def key(d):
 ids=d.get('identifiers',{});doi=(ids.get('doi') or '').strip().lower();doi=re.sub(r'^https?://(?:dx\.)?doi.org/','',doi)
 return 'doi:'+doi if doi else 'pmid:'+str(ids['pmid']) if ids.get('pmid') else d['id']
def main():
 stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');out=ROOT/'docs/retrieval_optimization'/stamp;(out/'raw').mkdir(parents=True)
 old=json.loads((ROOT/'docs/pancancer_wos/documents.json').read_text());prior={key(x['document']) for x in old}
 tasks=[(c,f) for c in CANCERS for f in FAMILIES];cutoff=datetime.date.today().isoformat()
 def run(task):
  cancer,family=task;q=field(CANCERS[cancer])+' AND '+field(FAMILIES[family])+f' AND FIRST_PDATE:[2000-01-01 TO {cutoff}]';cursor='*';hits=[];pages=[];error=None
  for page in range(2):
   url='https://www.ebi.ac.uk/europepmc/webservices/rest/search?'+urlencode(dict(query=q,format='json',resultType='core',pageSize=100,cursorMark=cursor))
   try:
    raw=subprocess.run(['curl','-fsS','--retry','1','--max-time','18',url],capture_output=True,check=True).stdout
    data=json.loads(raw);fp=out/'raw'/f'{cancer}-{family}-{page}.json';fp.write_bytes(raw);rows=data.get('resultList',{}).get('result',[])
    pages.append(dict(url=url,file=str(fp.relative_to(out)),sha256=hashlib.sha256(raw).hexdigest(),returned=len(rows),total_hits=data.get('hitCount')));hits+=rows
    nxt=data.get('nextCursorMark')
    if not rows or not nxt or nxt==cursor:break
    cursor=nxt
   except Exception as exc:error=type(exc).__name__;break
  return dict(cancer=cancer,family=family,query=q,pages=pages,hits=hits,error=error)
 results=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
  for r in pool.map(run,tasks):results.append(r);print(r['cancer'],r['family'],len(r['hits']),r['error'] or 'OK',flush=True)
 docs={};excluded=[];metrics=[];sets={}
 for r in results:
  ks=set();notices=0;abstracts=0
  for a in r.pop('hits'):
   d=dict(id=f"{a.get('source','unknown')}:{a['id']}",title=a.get('title',''),identifiers=dict(doi=a.get('doi'),pmid=a.get('pmid'),pmcid=a.get('pmcid')),abstract=a.get('abstractText'),publication_types=a.get('pubTypeList',{}),year=a.get('pubYear'),retraction_status='unknown',scientific_review='pending',provider='Europe PMC')
   if is_retracted(d):excluded.append(dict(document=d,reason='explicit_retraction',cancer=r['cancer'],family=r['family']));continue
   types=str(d['publication_types']).lower()
   if re.match(r'^(correction|erratum|corrigendum|editorial)\b',d['title'],re.I) or 'retraction' in types:notices+=1;continue
   k=key(d);ks.add(k);abstracts+=bool(d['abstract'])
   if k not in docs:docs[k]=dict(document=d,memberships=[],status='pending_retraction_and_relevance_review')
   member=dict(cancer=r['cancer'],family=r['family'])
   if member not in docs[k]['memberships']:docs[k]['memberships'].append(member)
  sets[(r['cancer'],r['family'])]=ks
  metrics.append(dict(cancer=r['cancer'],family=r['family'],unique_retained=len(ks),novel_vs_wos=len(ks-prior),overlap_vs_wos=len(ks&prior),novel_fraction=len(ks-prior)/len(ks) if ks else None,notice_exclusions=notices,error=r['error'],pages=len(r['pages']),total_hits=r['pages'][0]['total_hits'] if r['pages'] else None))
 for m in metrics:
  s=sets[(m['cancer'],m['family'])];base=sets[(m['cancer'],'baseline')]
  m['additional_vs_baseline_sample']=len(s-base) if m['family']!='baseline' else None
  if not base: m['additional_vs_baseline_sample']=None
  m['comparison_status']='complete_bounded_samples' if m['pages']==2 and next(x for x in metrics if x['cancer']==m['cancer'] and x['family']=='baseline')['pages']==2 else 'partial_or_failed_do_not_rank'
 def save(name,obj):(out/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2))
 save('queries.json',results);save('documents.json',list(docs.values()));save('excluded.json',excluded);save('metrics.json',metrics)
 # Stable random review sample, separate annotation fields from automated metadata.
 rng=random.Random(20261125);sample=[]
 for cancer in CANCERS:
  for family in FAMILIES:
   members=sorted(sets[(cancer,family)]);rng.shuffle(members)
   for k in members[:5]:
    d=docs[k]['document'];sample.append(dict(key=k,cancer=cancer,family=family,title=d['title'],doi=d['identifiers'].get('doi'),abstract=d.get('abstract') or '',disease_relevant='',target_evidence_relevant='',original_study='',retraction_checked='',reviewer='',reason=''))
 with (out/'review_sample.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(sample[0]) if sample else ['key']);w.writeheader();w.writerows(sample)
 summary=dict(run=stamp,queries=len(tasks),successful_queries=sum(not r['error'] for r in results),unique_documents=len(docs),novel_vs_wos=len(set(docs)-prior),explicit_retraction_exclusions=len(excluded),with_abstract=sum(bool(x['document']['abstract']) for x in docs.values()),human_review_sample_rows=len(sample),source='Europe PMC (complement to WoS; not WoS data)',active_library_modified=False)
 save('summary.json',summary)
 lines=['# 泛癌检索扩展与评价','',json.dumps(summary,ensure_ascii=False),'','## 方法与边界','','13个疾病分组 × 基线/功能扩展/RNA扩展3组关键词，每式最多2页×100条；按DOI、PMID去重。来源为Europe PMC，与已有WoS独立标记。默认API排序，尚非全面或饱和采集。','新增率、重叠率、摘要覆盖属于检索过程指标，不是准确率、召回率或科学证据评分。不同检索返回的有界样本无法证明哪个检索式总体更好，失败查询不可与成功查询直接排名。','明确撤稿记录与撤稿通知排除；unknown继续待核查，不晋级有效证据库。','', '## 自动评价','','|疾病|关键词组|保留去重|较WoS新增|较基线样本新增|状态|','|---|---|---|---|---|---|']
 for m in metrics:lines.append(f"|{m['cancer']}|{m['family']}|{m['unique_retained']}|{m['novel_vs_wos']}|{m['additional_vs_baseline_sample']}|{m['comparison_status']}|")
 lines+=['','## 人工评价与优化','','review_sample.csv按疾病×检索式随机抽5条，固定随机种子；重复文献可出现在不同检索式样本，评价时按分组统计，不能将重复行算独立论文。先判断疾病背景、靶点证据相关性、原始研究类型，再核验撤稿。未填写即未评价。','每组可计算precision@sample并给Wilson置信区间；总体召回率未知，不提供虚构召回率。可建立独立人工种子集计算已知文献命中率，须避免以当前检索返回结果自建测试集造成泄漏。','下一轮以审核错误分型调整：疾病误匹配→增加病理上下文；表达关联过多→增加扰动/救援/体内证据；RNA机制漏检→补转录本名称、ASO、gapmer；高重复低新增→转向近期文献/新癌种/新引文分支。新增率低只能触发检查，不能单独认定检索饱和。','原始响应、查询、页码、hash、异常保留；未下载全文，未调用模型生成生物学结论。']
 (out/'REPORT.md').write_text('\n'.join(lines)+'\n');print(json.dumps(summary,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
