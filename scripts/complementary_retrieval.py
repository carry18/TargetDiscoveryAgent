"""Build a durable complementary-source queue and merge staged source records.
WoS jobs require browser execution or an official export; no unattended browser worker.
"""
import datetime,hashlib,importlib.util,json,re,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from iterative_literature import key
from target_agent.evidence_db import is_retracted
BASE=ROOT/'docs/retrieval_optimization/20261125T065228Z';OUT=ROOT/'docs/complementary_retrieval';(OUT/'raw').mkdir(parents=True,exist_ok=True)
spec=importlib.util.spec_from_file_location('wos_parser',ROOT/'docs/pancancer_wos/process_exports.py');parser=importlib.util.module_from_spec(spec);spec.loader.exec_module(parser)
def read(path):return json.loads(path.read_text())
def save(name,value):(OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2))
def wos_query(q):
 # Translate fields explicitly; retain original source query and non-equivalence warning.
 text=re.sub(r'TITLE_ABS:', 'TS=',q['query']);text=re.sub(r' AND FIRST_PDATE:\[[^]]+\]',' AND PY=(2000-2026)',text)
 return text+' NOT TI=(retract*)'
def main():
 jobs=[];retries={(q['cancer'],q['family']):q for q in read(BASE/'retry/results.json')}
 for q in read(BASE/'queries.json'):
  retry=retries.get((q['cancer'],q['family']));bad=bool(retry['error']) if retry else bool(q['error'])
  pages=len(q['pages'])+len(retry['pages'] if retry else [])
  jobs.append(dict(id=q['cancer']+':'+q['family'],cancer=q['cancer'],family=q['family'],original_query=q['query'],wos_query=wos_query(q),query_equivalence='not_exact_TS_includes_keywords_and_index_coverage_differs',api_pages=pages,api_status='partial' if bad and pages else 'failed' if bad else 'bounded_sample_complete',next_provider='WoS' if bad else 'Europe PMC',next_action='supplement_missing_branch' if bad else 'next_page_or_keyword_revision',status='pending',attempts_observed=1+bool(retry),cooldown_policy='after_two_failed_rounds_switch_source_before_retry',requires_browser=bad))
 src=Path('/Users/hukairui/Downloads/savedrecs (16).txt');dst=OUT/'raw/renal_bladder_wos.txt'
 if src.exists() and not dst.exists():shutil.copy2(src,dst)
 records=parser.parse(dst) if dst.exists() else []
 # DOI first, PMID fallback, source ID fallback. Preserve all source memberships.
 merged={};excluded=[]
 def add(d,provenance):
  if is_retracted(d):excluded.append(dict(document=d,provenance=provenance));return
  k=key(d)
  if k not in merged:merged[k]=dict(document=d,source_records=[],scientific_review='pending',retraction_status='unknown')
  if provenance not in merged[k]['source_records']:merged[k]['source_records'].append(provenance)
 for x in read(ROOT/'docs/pancancer_wos/documents.json'):add(x['document'],dict(provider='WoS',artifact='docs/pancancer_wos/documents.json',source_id=x['document']['id']))
 for x in read(BASE/'retry/combined_documents.json'):add(x['document'],dict(provider='Europe PMC',artifact=str((BASE/'retry/combined_documents.json').relative_to(ROOT)),source_id=x['document']['id'],memberships=x.get('memberships',[])))
 before=set(merged);newbatch=[]
 for r in records:
  d=dict(id=parser.first(r,'UT'),title=parser.first(r,'TI'),identifiers=dict(doi=parser.first(r,'DI') or None,pmid=parser.first(r,'PM') or None,wos=parser.first(r,'UT')),abstract=parser.first(r,'AB') or None,publication_types=r.get('DT',[]),year=parser.first(r,'PY'),retraction_status='unknown',scientific_review='pending',provider='WoS')
  newbatch.append(d);add(d,dict(provider='WoS',artifact=str(dst.relative_to(ROOT)),source_id=d['id'],branch='renal_bladder',query='TS=("renal cell carcinoma" OR "bladder cancer") AND TS=(dependency OR essentiality OR "synthetic lethality" OR CRISPR OR antisense OR lncRNA) AND DT=(Article) NOT TI=(retract*)',range=[1,200],sort='times_cited_descending'))
 for job in jobs:
  if job['cancer']=='renal_bladder' and records:
   job['supplement_status']='broad_WoS_sample_acquired_original_query_not_completed';job['supplement_artifact']=str(dst.relative_to(ROOT));job['next_action']='screen_supplement_then_reconcile_missing_original_pages'
 stats=dict(wos_new_export_records=len(records),wos_new_export_new_unique=len(set(merged)-before),combined_unique=len(merged),explicit_retraction_hits=len(excluded),dual_provider_documents=sum(len({s['provider'] for s in n['source_records']})>1 for n in merged.values()),queue_jobs=len(jobs),wos_pending=sum(j['next_provider']=='WoS' for j in jobs),background_worker_running=False,active_evidence_library_modified=False)
 save('queue.json',jobs);save('documents.json',list(merged.values()));save('excluded.json',excluded);save('summary.json',stats)
 save('wos_batch.json',dict(records=newbatch,sha256=hashlib.sha256(dst.read_bytes()).hexdigest() if records else None,range=[1,200],provider='WoS',query_hits=2023))
 lines=['# WoS与直接查询互补执行','',json.dumps(stats,ensure_ascii=False,indent=2),'','## 轮询规则','','1. 同一检索目标先直接API分页，成功页逐页落盘。','2. 连续两轮失败，下一步切换WoS补主题/引文，不加大并发重复撞接口。','3. WoS完成后补API缺页或标识解析；WoS TS与API TITLE_ABS不等价，记录实际查询并单独评价。','4. 每轮按DOI/PMID/来源ID去重，保留双来源记录、页码与hash。撤稿记录排除，未知状态不晋级有效证据。','5. 对新增量、重叠、摘要覆盖和抽样相关性分别评价；失败不算零召回。','', '## 本次执行','','API多次失败 → WoS肾癌/膀胱癌查询（2023条命中）→ 网站范围导出1–200 → 本地解析、筛查、与API及既有WoS合并。','', '队列支持断点接续，但尚未接成无人值守的WoS浏览器worker，也未设置定时任务。后续执行以queue.json为依据；本轮有界样本不是检索饱和。']
 (OUT/'REPORT.md').write_text('\n'.join(lines)+'\n');print(json.dumps(stats,ensure_ascii=False,indent=2))
 assert len(records)==200,'Expected 200 actual exported records'
 assert len({key(x['document']) for x in merged.values()})==len(merged)
 assert all(x['retraction_status']=='unknown' for x in merged.values())
if __name__=='__main__':main()
