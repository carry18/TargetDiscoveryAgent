"""Fetch figure images and explicitly linked SI from verified PMC article HTML.
Runs as a second stage after each article's text has been persisted.
"""
import io,argparse,concurrent.futures,hashlib,json,os,re,time,zipfile
from html import unescape
from pathlib import Path
from urllib.parse import urljoin,urlparse
from .fulltext_sources import request,html_structure
from .fulltext_acquisition import ROOT,BASE,connect,atomic,persist,now,sha


def text(value):return ' '.join(unescape(re.sub('<[^>]*>',' ',value)).split())

def extract(html,base):
 figures=[];supplements=[]
 for match in re.finditer(r'<figure\b([^>]*)>(.*?)</figure>',html,re.S|re.I):
  attrs,body=match.groups();ident=re.search(r'\bid=[\"\']([^\"\']+)',attrs)
  caption=re.search(r'<figcaption[^>]*>(.*?)</figcaption>',body,re.S|re.I)
  heading=re.search(r'<h[2-6][^>]*>(.*?)</h[2-6]>',body,re.S|re.I)
  imgs=[urljoin(base,unescape(m)) for m in re.findall(r'<img\b[^>]*\bsrc=[\"\']([^\"\']+)',body,re.I)]
  figures.append(dict(id=ident.group(1) if ident else 'figure-'+str(len(figures)),label=text(heading.group(1)) if heading else '',caption=text(caption.group(1)) if caption else '',graphics=imgs,matched_images=[]))
 # Only article-local supplementary attachment paths, never main PDF/repository links.
 for href,label in re.findall(r'<a\b[^>]*\bhref=[\"\']([^\"\']+)[\"\'][^>]*>(.*?)</a>',html,re.S|re.I):
  href=unescape(href);url=urljoin(base,href);parsed=urlparse(url)
  if parsed.hostname not in {'pmc.ncbi.nlm.nih.gov','www.ncbi.nlm.nih.gov','cdn.ncbi.nlm.nih.gov'}:continue
  if '/bin/' not in parsed.path:continue
  if not any(x in (href+' '+text(label)).lower() for x in ['supp','mmc','additional','appendix','esm','media']):continue
  if url not in [s['url'] for s in supplements]:supplements.append(dict(url=url,caption=text(label),id='attachment-'+str(len(supplements))))
 return figures,supplements


def valid_file(raw,kind,url):
 if not raw:raise ValueError('empty_asset')
 if raw.lstrip()[:100].lower().startswith((b'<!doctype html',b'<html',b'<?xml')):raise ValueError('asset_is_webpage_or_xml')
 if kind=='figure_image':
  if not (raw.startswith((b'\xff\xd8\xff',b'\x89PNG\r\n\x1a\n',b'GIF8',b'II*\x00',b'MM\x00*')) or raw.startswith(b'RIFF') and raw[8:12]==b'WEBP'):raise ValueError('invalid_image')
 else:
  suffix=Path(urlparse(url).path).suffix.lower()
  if suffix=='.pdf' and not raw.startswith(b'%PDF-'):raise ValueError('invalid_pdf')
  if suffix in {'.zip','.docx','.xlsx','.pptx'} and not zipfile.is_zipfile(io.BytesIO(raw)):raise ValueError('invalid_archive_asset')
  if suffix in {'.doc','.xls','.ppt'} and not raw.startswith(b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1'):raise ValueError('invalid_office_asset')


def acquire_assets(row):
 row=dict(row);r=json.loads(row['payload']);out=BASE/'articles'/hashlib.sha256(row['id'].encode()).hexdigest()[:16]
 rel=r.get('structure_path')
 if not rel:return dict(id=row['id'],status='no_structure')
 structure=json.loads((ROOT/rel).read_text());pmc=row['pmcid']
 if not pmc:return dict(id=row['id'],status='publisher_assets_pending')
 url=f'https://pmc.ncbi.nlm.nih.gov/articles/{pmc}/';attempts=[]
 try:
  html_path=out/'article.html'
  if html_path.exists():raw=html_path.read_bytes()
  else:
   raw,final,_=request(url,12);html_structure(raw,pmc,row['doi']);html_path.write_bytes(raw);url=final
  html_structure(raw,pmc,row['doi'])
  figures,supplements=extract(raw.decode('utf-8','replace'),url)
  # XML and HTML may label the same figure with different IDs. Match the
  # explicit graphic filename as well, keeping the original XML locator.
  for fig in figures:
   names={Path(urlparse(g).path).stem for g in fig['graphics'] if g}
   match=next((old for old in structure.get('figures',[]) if old.get('id')==fig['id'] or names & {Path(urlparse(g).path).stem for g in old.get('graphics',[]) if g}),None)
   if match:fig['id']=match['id']

  assets=list(r.get('assets',[]));existing={a.get('source_url'):a for a in assets}
  targets=[('figure_image',link,f) for f in figures for link in f['graphics']]+[('supplement',s['url'],s) for s in supplements]
  if len(targets)>200:raise ValueError('asset_link_limit')
  successes=0
  for kind,link,owner in targets:
   host=urlparse(link).hostname
   if host not in {'cdn.ncbi.nlm.nih.gov','pmc.ncbi.nlm.nih.gov','www.ncbi.nlm.nih.gov'}:
    attempts.append(dict(url=link,status='external_asset_pending'));continue
   try:
    asset=existing.get(link)
    if asset:
     path=ROOT/asset['path']
     if not path.exists() or sha(path)!=asset['sha256']:asset=None
    if not asset:
     data,final,ct=request(link,15);valid_file(data,kind,final)
     name=Path(urlparse(final).path).name or 'asset';name=re.sub(r'[^\w.\-]','_',name)[:150]
     path=out/'assets'/(hashlib.sha256(link.encode()).hexdigest()[:12]+'-'+name);path.parent.mkdir(exist_ok=True);path.write_bytes(data)
     asset=dict(kind=kind,path=str(path.relative_to(ROOT)),sha256=sha(path),source_url=link,final_url=final,content_type=ct,original_name=name)
     if kind=='figure_image':asset.update(figure_id=owner['id'],caption=owner['caption'],label=owner['label'])
     else:asset['supplement_id']=owner['id']
     assets.append(asset);existing[link]=asset
    successes+=1
    if kind=='figure_image':owner['matched_images'].append(dict(asset))
    attempts.append(dict(url=link,status='verified_asset',kind=kind))
   except Exception as e:attempts.append(dict(url=link,status='asset_fetch_failed',error=str(e)[:200]))
  # Keep JATS figures when HTML has no matching representation; merge by explicit ID.
  current={f['id']:f for f in structure.get('figures',[])}
  for f in figures:current[f['id']]=f
  structure['figures']=list(current.values());structure['pmc_supplement_links']=supplements
  structure['assets_listing_source']=url;atomic(ROOT/rel,structure)
  r.update(assets=assets,asset_page_url=url,asset_attempts=attempts,assets_checked_at=now(),figures_status='matched_figures_available' if any(f['matched_images'] for f in figures) else 'not_listed_or_unavailable',supplements_status='linked_supplements_obtained_completeness_not_verified' if supplements and all(s['url'] in existing for s in supplements) else 'linked_supplements_pending' if supplements else 'not_listed_on_pmc_page')
  if targets and successes==len(targets):r['status']='fulltext_assets_obtained'
  persist(row,r,assets)
  return dict(id=row['id'],status=r['status'],assets_obtained=successes,assets_listed=len(targets))
 except Exception as e:
  r.update(asset_attempts=[dict(url=url,status='asset_page_failed',error=str(e)[:200])],assets_checked_at=now());persist(row,r,r.get('assets',[]))
  return dict(id=row['id'],status='asset_page_failed',error=str(e)[:200])


def run(follow_pid=None,workers=2):
 if not 1<=workers<=8:raise ValueError('workers must be 1..8')
 seen=set();results=[];pending={}
 with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
  while True:
   for f in list(pending):
    if f.done():
     try:r=f.result()
     except Exception as e:r=dict(id=pending[f],status='worker_error',error=str(e)[:200])
     results.append(r);print(json.dumps(r),flush=True);del pending[f]
     atomic(BASE/'assets_worker.json',dict(state='running',pid=os.getpid(),processed=len(results),assets_obtained=sum(x.get('assets_obtained',0) for x in results),recent=results[-5:]))
   if len(pending)<workers:
    c=connect();rows=[dict(r) for r in c.execute("SELECT * FROM articles WHERE status IN ('fulltext_obtained_assets_pending','fulltext_and_asset_package_obtained') AND pmcid IS NOT NULL AND json_extract(payload,'$.assets_checked_at') IS NULL")];c.close()
    for row in rows:
     if row['id'] in seen or json.loads(row['payload']).get('assets_checked_at'):continue
     seen.add(row['id']);pending[pool.submit(acquire_assets,row)]=row['id']
     if len(pending)>=workers:break
   alive=False
   if follow_pid:
    try:os.kill(follow_pid,0);alive=True
    except ProcessLookupError:pass
    for state_file in ['worker.json','recovery_worker.json']:
     if (BASE/state_file).exists():
      w=json.loads((BASE/state_file).read_text())
      if w.get('pid')==follow_pid and w.get('state','').startswith('finished'):alive=False
   if not pending and not alive:break
   time.sleep(1)
 atomic(BASE/'assets_worker.json',dict(state='finished',finished_at=now(),processed=len(results),assets_obtained=sum(x.get('assets_obtained',0) for x in results)))
 atomic(BASE/'assets_results.json',results)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--follow-pid',type=int);p.add_argument('--workers',type=int,default=2);a=p.parse_args();run(a.follow_pid,a.workers)
