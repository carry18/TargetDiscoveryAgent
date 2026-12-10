"""One bounded OA-location recovery pass after the primary full-library pass."""
import argparse,concurrent.futures,json,os,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from target_agent.fulltext_acquisition import connect,BASE,atomic,now,acquire,summary

def run(pid):
 atomic(BASE/'recovery_worker.json',dict(pid=os.getpid(),state='waiting_for_primary',started_at=now()))
 while True:
  state=json.loads((BASE/'worker.json').read_text()) if (BASE/'worker.json').exists() else {}
  if state.get('pid')==pid and state.get('state','').startswith('finished'):break
  try:os.kill(pid,0)
  except ProcessLookupError:raise RuntimeError('Primary worker exited without completion marker')
  time.sleep(2)
 # The discovery pass is complete when launched; its input is a fixed snapshot.
 locations=json.loads((BASE/'openalex_locations.json').read_text())['locations']
 title_matches=json.loads((BASE/'title_locations.json').read_text()).get('matches',{}) if (BASE/'title_locations.json').exists() else {}
 c=connect();rows=[dict(r) for r in c.execute('select * from articles')];c.close()
 jobs=[]
 from target_agent.fulltext_sources import norm_doi
 for row in rows:
  payload=json.loads(row['payload'])
  if str(payload.get('fulltext_status','')).startswith('verified_') or row['status'] in {'identity_mismatch','retracted_excluded'}:continue
  tried_oa=any(str(x.get('source','')).startswith('openalex') for x in payload.get('discovered_urls',[]))
  wrong_format=any('application/pdf' in str(x.get('content_type','')).lower() and x.get('format')!='pdf' for x in payload.get('attempts',[]))
  if tried_oa and not wrong_format:continue

  resolved=title_matches.get(row['id'])
  if resolved and row['doi'] and norm_doi(row['doi'])!=resolved['doi']:resolved=None
  if resolved:
   row['doi']=resolved['doi'];payload['metadata_resolution']=resolved
   row['payload']=json.dumps(payload,ensure_ascii=False)
   c=connect()
   with c:c.execute('UPDATE articles SET doi=?,payload=? WHERE id=? AND doi IS NULL',(row['doi'],row['payload'],row['id']))
   c.close()
   jobs.append((row,resolved['locations'] or None))
  else:
   leads=locations.get(norm_doi(row['doi']),[])
   if leads:jobs.append((row,leads))
 atomic(BASE/'recovery_worker.json',dict(pid=os.getpid(),state='running',scope=len(jobs),started_at=now()))
 results=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
  future={pool.submit(acquire,row,locations=leads):row['id'] for row,leads in jobs}
  for f in concurrent.futures.as_completed(future):
   try:status=f.result()
   except Exception as e:status='worker_error:'+str(e)[:200]
   results.append(dict(id=future[f],status=status));print(future[f],status,flush=True);summary()
   atomic(BASE/'recovery_worker.json',dict(pid=os.getpid(),state='running',scope=len(jobs),processed=len(results),recent=results[-5:]))
 atomic(BASE/'recovery_results.json',results)
 atomic(BASE/'recovery_worker.json',dict(pid=os.getpid(),state='finished',scope=len(jobs),processed=len(results),finished_at=now()))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--follow-pid',required=True,type=int);run(p.parse_args().follow_pid)
