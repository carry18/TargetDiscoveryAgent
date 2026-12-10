"""Validate and register a browser navigation download; never promote scientific review."""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from target_agent.fulltext_acquisition import ROOT,BASE,connect,persist,atomic,now
from target_agent.fulltext_assets import valid_file

def run(item):
 p=Path(item['path']).resolve()
 if not p.is_relative_to(ROOT.resolve()):raise ValueError('download outside project')
 raw=p.read_bytes();digest=hashlib.sha256(raw).hexdigest()
 if digest!=item['sha256']:raise ValueError('download hash mismatch')
 kind='figure_image' if item['kind']=='figure' else 'supplement'
 valid_file(raw,kind,item['url'])
 c=connect();row=dict(c.execute('select * from articles where id=?',(item['document_id'],)).fetchone());c.close();r=json.loads(row['payload'])
 a=dict(kind=kind,path=str(p.relative_to(ROOT)),sha256=digest,source_url=item['url'],final_url=item.get('eventUrl'),content_type=item.get('contentType'),original_name=item.get('original_name'),method='browser_navigation_response',bytes=len(raw))
 structure_path=r.get('structure_path');structure=json.loads((ROOT/structure_path).read_text()) if structure_path else {}
 if kind=='figure_image':
  for f in structure.get('figures',[]):
   if item['url'] in f.get('graphics',[]):
    a.update(figure_id=f.get('id'),caption=f.get('caption'),label=f.get('label'))
    f['matched_images']=[x for x in f.get('matched_images',[]) if x.get('source_url')!=item['url']]+[dict(a)]
 r['assets']=[x for x in r.get('assets',[]) if x.get('source_url')!=item['url']]+[a]
 r['asset_attempts']=[x for x in r.get('asset_attempts',[]) if x.get('url')!=item['url']]+[dict(url=item['url'],status='verified_browser_download',kind=kind,method=a['method'])]
 obtained={x.get('source_url') for x in r['assets']}
 si=[s['url'] for s in structure.get('pmc_supplement_links',[])]
 figures=[u for f in structure.get('figures',[]) for u in f.get('graphics',[]) if u and u.startswith('https://')]
 if si:r['supplements_status']='linked_supplements_obtained_completeness_not_verified' if all(u in obtained for u in si) else 'linked_supplements_pending'
 if kind=='figure_image':r['figures_status']='matched_figures_available'
 if structure.get('assets_listing_source') and si+figures and all(u in obtained for u in si+figures):r['status']='fulltext_assets_obtained'
 r['browser_asset_checked_at']=now()
 if structure_path:atomic(ROOT/structure_path,structure)
 persist(row,r,r['assets'])
 print(json.dumps(dict(ok=True,id=row['id'],kind=kind,path=a['path'],bytes=len(raw))))
if __name__=='__main__':run(json.load(sys.stdin))
