"""Inventory actual full-library acquisition results, never equate attempts with success."""
import csv,json,sqlite3,sys,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from target_agent.fulltext_acquisition import ROOT,BASE,now,atomic,summary

def report():
 out=ROOT/'output/full_library_acquisition';out.mkdir(exist_ok=True)
 c=sqlite3.connect(BASE/'acquisition.sqlite3');c.row_factory=sqlite3.Row
 rows=[dict(x) for x in c.execute('select * from articles')]
 statuses=collections.Counter(r['status'] for r in rows);sources=collections.Counter();asset_counts=collections.Counter()
 unresolved=[];missing_assets=[];inventory=[]
 for row in rows:
  p=json.loads(row['payload']);verified=str(p.get('fulltext_status','')).startswith('verified_')
  record=dict(id=row['id'],title=row['title'],doi=row['doi'],pmcid=row['pmcid'],status=row['status'],fulltext_verified=verified,source=p.get('source'),figures_status=p.get('figures_status'),supplements_status=p.get('supplements_status'),structure_path=p.get('structure_path'),assets=p.get('assets',[]))
  inventory.append(record)
  if verified:sources[p.get('source','unknown')]+=1
  else:unresolved.append([row['id'],row['title'],row['doi'],row['pmcid'],row['status'],json.dumps(p.get('attempts',[]),ensure_ascii=False)])
  if verified and row['status'] not in {'fulltext_assets_obtained','fulltext_and_asset_package_obtained'}:
   missing_assets.append([row['id'],row['title'],row['doi'],row['pmcid'],p.get('figures_status'),p.get('supplements_status'),json.dumps(p.get('asset_attempts',[]),ensure_ascii=False)])
 for x in c.execute('select kind,count(*) from assets group by kind'):asset_counts[x[0]]=x[1]
 c.close()
 for name,header,data in [('unresolved.tsv',['id','title','doi','pmcid','status','attempts'],unresolved),('assets_missing.tsv',['id','title','doi','pmcid','figures_status','supplements_status','attempts'],missing_assets)]:
  with (out/name).open('w',newline='') as f:
   w=csv.writer(f,delimiter='\t');w.writerow(header);w.writerows(data)
 with (out/'inventory.jsonl').open('w') as f:
  for row in inventory:f.write(json.dumps(row,ensure_ascii=False)+'\n')
 workers={}
 for filename in ['worker.json','recovery_worker.json','assets_worker.json','browser_worker.json']:
  if (BASE/filename).exists():workers[filename]=json.loads((BASE/filename).read_text()).get('state')
 result=dict(workers=workers,updated_at=now(),documents=len(rows),text_verified=sum(sources.values()),text_unresolved=len(unresolved),with_pmcid=sum(bool(r['pmcid']) for r in rows),statuses=dict(statuses),text_sources=dict(sources),assets=dict(asset_counts),asset_gaps=len(missing_assets))
 atomic(out/'summary.json',result);summary()
 lines=['# 全库全文与资源补采', '',f'更新时间（UTC）：{result["updated_at"]}', '', '任务状态：'+json.dumps(workers,ensure_ascii=False), '',f'- 全库：{len(rows)}篇；有PMCID：{result["with_pmcid"]}篇。',f'- 已保存并通过身份/正文校验：{result["text_verified"]}篇；尚未取得：{len(unresolved)}篇。',f'- 正文已取得但图/SI仍有缺口或完整性待确认：{len(missing_assets)}篇。','', '## 正文来源', '', '|来源|篇数|','|---|---:|']
 lines += [f'|{s}|{n}|' for s,n in sources.items()]
 lines += ['', '## 文件类型', '', '|类型|文件数|','|---|---:|']+[f'|{s}|{n}|' for s,n in asset_counts.items()]
 lines += ['', '## 范围与限制', '', '正文成功、页面列出的附件成功与全部补充材料完整性是不同状态。无下载结果不等于无相关证据。XML、BioC、HTML和PDF文字均未自动升级为实验结论。', '', '未取得正文见 unresolved.tsv；图/SI待办见 assets_missing.tsv；逐篇来源、路径及文件hash见 inventory.jsonl。CSV/TSV中的失败状态保留当前口径，可回查SQLite历史attempts。']
 (out/'REPORT.md').write_text('\n'.join(lines)+'\n');print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':report()
