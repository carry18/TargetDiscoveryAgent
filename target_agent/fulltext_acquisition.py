"""Resumable OA text/assets acquisition. Every outcome is persisted, never inferred from exit code."""
import uuid,os,argparse,concurrent.futures,datetime,hashlib,json,re,shutil,sqlite3,subprocess,time,zipfile
from pathlib import Path,PurePosixPath
import xml.etree.ElementTree as ET
from urllib.parse import urlencode
from .fulltext_sources import retrieve,route_available,route_failure
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'data/fulltext';HREF='{http://www.w3.org/1999/xlink}href'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def atomic(p,x):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);t=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp');t.write_text(json.dumps(x,ensure_ascii=False,indent=2));t.replace(p)
def connect():
 BASE.mkdir(exist_ok=True);c=sqlite3.connect(BASE/'acquisition.sqlite3',timeout=30);c.row_factory=sqlite3.Row;c.execute('PRAGMA journal_mode=WAL');c.executescript('CREATE TABLE IF NOT EXISTS articles(id TEXT PRIMARY KEY,title TEXT,doi TEXT,pmcid TEXT,status TEXT,payload TEXT);CREATE TABLE IF NOT EXISTS attempts(id INTEGER PRIMARY KEY,article_id TEXT,created_at TEXT,status TEXT,payload TEXT);CREATE TABLE IF NOT EXISTS assets(article_id TEXT,kind TEXT,path TEXT,sha256 TEXT,payload TEXT,PRIMARY KEY(article_id,path));');return c
def fetch(url,path,timeout=18):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);part=path.with_suffix(path.suffix+'.part')
 try:
  p=subprocess.run(['curl','-fLsS','--connect-timeout','8','--max-time',str(timeout),'--max-filesize','150000000','--proto','=https','--proto-redir','=https',url,'-o',str(part)],capture_output=True,timeout=timeout+5)
  if p.returncode:raise RuntimeError('HTTP_or_network_failure_'+str(p.returncode))
  if not part.exists() or not part.stat().st_size:raise ValueError('empty_response')
  part.replace(path)
 finally:
  if part.exists():part.unlink()
def text(n):return ' '.join(''.join(n.itertext()).split()) if n is not None else ''
def dk(x):return re.sub(r'^https?://(?:dx\.)?doi.org/','',str(x or '').lower().strip()).rstrip('.')
def prepare():
 c=connect();data=json.loads((ROOT/'docs/complementary_retrieval/documents_with_journal_expansion.json').read_text());lookup={}
 for parent in [ROOT/'docs/retrieval_optimization/20261125T065228Z',ROOT/'docs/ncrna_journal_expansion/20261125T094907Z']:
  for f in parent.rglob('*.json'):
   if f.parent.name!='raw':continue
   try:records=json.loads(f.read_text()).get('resultList',{}).get('result',[])
   except (ValueError,AttributeError):continue
   for r in records:
    if r.get('pmcid'):
     for k in [dk(r.get('doi')),str(r.get('pmid') or '')]:
      if k:lookup[k]=r['pmcid']
 with c:
  for x in data:
   d=x['document'];i=d.get('identifiers',{});pmc=i.get('pmcid') or lookup.get(dk(i.get('doi'))) or lookup.get(str(i.get('pmid') or ''))
   c.execute('INSERT OR IGNORE INTO articles VALUES (?,?,?,?,?,?)',(d['id'],d['title'],i.get('doi'),pmc,'pending',json.dumps(dict(document=d,source_records=x.get('source_records',[])),ensure_ascii=False)))
   c.execute("UPDATE articles SET pmcid=coalesce(pmcid,?),status=CASE WHEN status='pending_si_choice' THEN 'pending' ELSE status END WHERE id=?",(pmc,d['id']))
 c.close()
def persist(row,r,assets):
 c=connect()
 with c:
  c.execute('UPDATE articles SET status=?,payload=? WHERE id=?',(r['status'],json.dumps(r,ensure_ascii=False),row['id']));c.execute('INSERT INTO attempts(article_id,created_at,status,payload) VALUES (?,?,?,?)',(row['id'],now(),r['status'],json.dumps(r,ensure_ascii=False)))
  for a in assets:c.execute('INSERT OR REPLACE INTO assets VALUES (?,?,?,?,?)',(row['id'],a['kind'],a['path'],a['sha256'],json.dumps(a,ensure_ascii=False)))
 c.close();atomic(BASE/'articles'/hashlib.sha256(row['id'].encode()).hexdigest()[:16]/'manifest.json',r)
def acquire(row,locations=None):
 row=dict(row);out=BASE/'articles'/hashlib.sha256(row['id'].encode()).hexdigest()[:16];out.mkdir(parents=True,exist_ok=True);old=json.loads(row['payload']);r=dict(id=row['id'],title=row['title'],doi=row['doi'],pmcid=row['pmcid'],document=old.get('document'),include_si=True,started_at=now(),status='pending',fulltext_status='not_attempted',figures_status='not_attempted',supplements_status='not_attempted',attempts=[],assets=[]);assets=[]
 choice=json.loads((BASE/'batch_choice.json').read_text()) if (BASE/'batch_choice.json').exists() else {}
 if not isinstance(choice.get('include_si'),bool):raise ValueError('Explicit batch SI choice required')
 r['include_si']=choice['include_si'];r['source_records']=old.get('source_records',[])
 if old.get('metadata_resolution'):r['metadata_resolution']=old['metadata_resolution']
 result=retrieve(row['pmcid'],row['doi'],out,title=row['title'],locations=locations)
 r.update(attempts=result['attempts'],discovered_urls=result.get('discovered_urls',[]))
 if not result['ok']:
  r.update(status=result['status'],fulltext_status=result['status'],finished_at=now());persist(row,r,[]);return r['status']
 structure=result['structure'];figures=structure['figures']
 asset=dict(kind='fulltext_'+result['format'],path=str(Path(result['path']).relative_to(ROOT)),sha256=result['sha256'],source_url=result['url'])
 assets.append(asset);structure.update(source=result['source'],source_url=result['url'],format=result['format'],raw_sha256=result['sha256'])
 atomic(out/'article_structure.json',structure)
 r.update(status='fulltext_obtained_assets_pending',fulltext_status='verified_'+result['format'],license_text=structure['license_text'],structure_path=str((out/'article_structure.json').relative_to(ROOT)),source=result['source'])
 if not row['pmcid'] or not choice['include_si']:
  r.update(assets=assets,finished_at=now(),supplements_status='not_requested' if not choice['include_si'] else 'publisher_assets_pending',figures_status='pending_assets');persist(row,r,assets);return r['status']
 prefix='https://www.ebi.ac.uk/europepmc/webservices/rest/'+row['pmcid']
 url=prefix+'/supplementaryFiles';archive=out/'supplementaryFiles.zip'
 try:
  if not archive.exists():
   if not route_available(url):raise ValueError('source_cooldown')
   fetch(url,archive,18)
  if not zipfile.is_zipfile(archive):
   archive.unlink(missing_ok=True)
   raise ValueError('response_not_zip')
  with zipfile.ZipFile(archive) as z:
   if sum(i.file_size for i in z.infolist())>500_000_000:raise ValueError('archive_over_500MB_uncompressed')
   for info in z.infolist():
    rel=PurePosixPath(info.filename)
    if info.is_dir():continue
    if rel.is_absolute() or '..' in rel.parts or (info.external_attr>>16&0o170000)==0o120000:raise ValueError('unsafe_archive_member')
    dst=out/'assets'/str(rel);dst.parent.mkdir(parents=True,exist_ok=True)
    with z.open(info) as src,dst.open('wb') as f:shutil.copyfileobj(src,f)
    kind='image_candidate' if dst.suffix.lower() in {'.png','.jpg','.jpeg','.gif','.tif','.tiff','.webp'} else 'package_asset'
    if dst.suffix.lower()=='.pdf':
     with dst.open('rb') as f:kind='pdf_asset' if f.read(5)==b'%PDF-' else 'invalid_pdf_response'
    a=dict(kind=kind,path=str(dst.relative_to(ROOT)),sha256=sha(dst),source_url=url,original_name=info.filename)
    for fig in figures:
     if kind=='image_candidate' and any(Path(g).stem==dst.stem for g in fig['graphics']):a.update(kind='figure_image',figure_id=fig['id'],caption=fig['caption'],label=fig['label']);fig['matched_images'].append(dict(a))
    for sup in structure['supplements']:
     if any(Path(link).name==dst.name for link in sup['links']):a.update(kind='supplement',supplement_id=sup['id'])
    assets.append(a)
  atomic(out/'article_structure.json',structure);r.update(status='fulltext_and_asset_package_obtained',figures_status='matched_figures_available' if any(f['matched_images'] for f in figures) else 'not_matched',supplements_status='package_downloaded_completeness_not_verified')
 except Exception as exc:
  if str(exc)!='source_cooldown':route_failure(url)
  r.update(figures_status='pending_assets',supplements_status='failed_or_unavailable_not_absent');r['attempts'].append(dict(source='europe_pmc_assets',url=url,status='source_cooldown' if str(exc)=='source_cooldown' else 'asset_fetch_failed',error=str(exc)[:100]))
 r.update(assets=assets,finished_at=now());persist(row,r,assets);return r['status']
def resolve_missing():
 c=connect();rows=[dict(r) for r in c.execute("SELECT * FROM articles WHERE pmcid IS NULL AND status='pending'")];c.close()
 for start in range(0,len(rows),60):
  batch=rows[start:start+60];terms=[]
  for r in batch:
   d=json.loads(r['payload']).get('document') or {};pmid=d.get('identifiers',{}).get('pmid')
   if pmid:terms.append('EXT_ID:'+str(pmid))
   elif r['doi']:terms.append('DOI:"'+r['doi']+'"')
  if not terms:continue
  url='https://www.ebi.ac.uk/europepmc/webservices/rest/search?'+urlencode(dict(query=' OR '.join(terms),format='json',resultType='core',pageSize=1000));cache=BASE/'metadata'/('resolve-'+hashlib.sha256(url.encode()).hexdigest()[:16]+'.json')
  try:
   if not cache.exists():fetch(url,cache,16)
   hits=json.loads(cache.read_text()).get('resultList',{}).get('result',[]);bd={dk(h['doi']):h for h in hits if h.get('doi')};bp={str(h['pmid']):h for h in hits if h.get('pmid')};c=connect()
   with c:
    for r in batch:
     d=json.loads(r['payload']).get('document') or {};h=bd.get(dk(r['doi'])) or bp.get(str(d.get('identifiers',{}).get('pmid')))
     if h and h.get('pmcid'):c.execute('UPDATE articles SET pmcid=? WHERE id=?',(h['pmcid'],r['id']))
   c.close();print('metadata_batch',start,len(hits),flush=True)
  except Exception as exc:print('metadata_failed',start,type(exc).__name__,flush=True)
  time.sleep(.3)
def summary():
 c=connect();s=dict(updated_at=now(),statuses={r[0]:r[1] for r in c.execute('SELECT status,count(*) FROM articles GROUP BY status')},assets={r[0]:r[1] for r in c.execute('SELECT kind,count(*) FROM assets GROUP BY kind')},include_si=json.loads((BASE/'batch_choice.json').read_text()).get('include_si') if (BASE/'batch_choice.json').exists() else None);c.close();atomic(BASE/'progress.json',s);return s
def run(workers=2,limit=10,retry_failed=False,article_ids=None,retry_assets=False,revalidate_identities=False):
 if workers<1 or workers>4 or limit<1:raise ValueError('workers must be 1..4 and limit positive')
 choice=json.loads((BASE/'batch_choice.json').read_text()) if (BASE/'batch_choice.json').exists() else {}
 if not isinstance(choice.get('include_si'),bool):raise ValueError('Explicit batch SI choice required')
 prepare();c=connect()
 states=['pending']
 if retry_failed:states+=['fulltext_unavailable_or_network_failure','retryable_failure','fulltext_unavailable','restricted_xml','challenge_page','institutional_or_publisher_oa_pending']
 if retry_assets:states+=['fulltext_obtained_assets_pending']
 if revalidate_identities:states+=['identity_mismatch']
 sql='SELECT * FROM articles WHERE status IN ('+','.join('?' for _ in states)+')'
 params=list(states)
 if article_ids:
  sql+=' AND id IN ('+','.join('?' for _ in article_ids)+')';params+=article_ids
 rows=[dict(r) for r in c.execute(sql+' ORDER BY CASE WHEN pmcid IS NOT NULL THEN 0 ELSE 1 END,id LIMIT ?',params+[limit])];c.close()
 atomic(BASE/'worker.json',dict(pid=os.getpid(),state='running',started_at=now(),scope=len(rows),include_si=choice['include_si']));errors=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
  futures={pool.submit(acquire,r):r['id'] for r in rows}
  for f in concurrent.futures.as_completed(futures):
   try:print(futures[f],f.result(),flush=True)
   except Exception as e:
    errors.append(dict(article_id=futures[f],error=type(e).__name__+': '+str(e)[:200]));print('worker_error',futures[f],type(e).__name__,str(e)[:200],flush=True)
   summary()
 atomic(BASE/'worker.json',dict(pid=os.getpid(),state='finished_with_errors' if errors else 'finished',finished_at=now(),scope=len(rows),include_si=choice['include_si'],errors=errors))
 atomic(BASE/'run_finished.json',dict(finished_at=now(),processed=len(rows),errors=errors,summary=summary(),note='Bounded batch finished; unresolved records remain pending or failed, not absent evidence.'))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--prepare',action='store_true');p.add_argument('--workers',type=int,default=2);p.add_argument('--limit',type=int,default=10);p.add_argument('--retry-failed',action='store_true');p.add_argument('--retry-assets',action='store_true');p.add_argument('--revalidate-identities',action='store_true');p.add_argument('--article-id',action='append');a=p.parse_args()
 if a.prepare:prepare();print(json.dumps(summary(),ensure_ascii=False))
 else:run(a.workers,a.limit,a.retry_failed,a.article_id,a.retry_assets,a.revalidate_identities)
