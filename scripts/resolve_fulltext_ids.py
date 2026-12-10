"""Resolve missing PMCID via NCBI ID converter, retaining every raw response."""
import json,sys,time,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from target_agent.fulltext_acquisition import connect,BASE,atomic,now
from target_agent.fulltext_sources import request,norm_doi
from urllib.parse import urlencode

def run():
 c=connect();rows=[dict(r) for r in c.execute('SELECT * FROM articles WHERE pmcid IS NULL')];c.close()
 added=0;failed=0
 # Separate identifier types; NCBI infers idtype from the batch.
 for kind in ['pmid','doi']:
  lookup={}
  for row in rows:
   document=json.loads(row['payload']).get('document') or {}
   ids=document.get('identifiers',{})
   value=str(ids.get('pmid') or '').strip() if kind=='pmid' else norm_doi(row['doi']) if not ids.get('pmid') else ''
   if value:lookup.setdefault(value,[]).append(row)
  keys=list(lookup)
  for start in range(0,len(keys),100):
   batch=keys[start:start+100]
   url='https://www.ncbi.nlm.nih.gov/pmc/utils/idconv/v1.0/?'+urlencode(dict(ids=','.join(batch),format='json',tool='TargetDiscoveryAgent',idtype=kind))
   path=BASE/'metadata'/('idconv-'+hashlib.sha256(url.encode()).hexdigest()[:20]+'.json');path.parent.mkdir(exist_ok=True)
   try:
    if path.exists():raw=path.read_bytes()
    else:raw,_,_=request(url,18);path.write_bytes(raw)
    data=json.loads(raw)
    if data.get('status')!='ok':raise ValueError('idconv response not ok')
    c=connect()
    with c:
     for hit in data.get('records',[]):
      key=str(hit.get('requested-id') or hit.get(kind) or '')
      if kind=='doi':key=norm_doi(key)
      for row in lookup.get(key,[]):
       if not hit.get('pmcid'):continue
       if row['doi'] and hit.get('doi') and norm_doi(row['doi'])!=norm_doi(hit['doi']):continue
       cur=c.execute('UPDATE articles SET pmcid=? WHERE id=? AND pmcid IS NULL',(hit['pmcid'],row['id']));added+=cur.rowcount
    c.close()
    print(kind,start,'added_total',added,flush=True)
   except Exception as e:failed+=1;print('failed',kind,start,str(e)[:150],flush=True)
 atomic(BASE/'id_resolution.json',dict(finished_at=now(),initial_missing=len(rows),added=added,failed_batches=failed))
if __name__=='__main__':run()
