"""Prepare a definite paper queue and resume lawful OA acquisition via nature-downloader.
Preparation is local only. Running requires an explicit batch SI choice.
"""
import argparse,datetime,hashlib,json,shutil,sqlite3,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'data/fulltext'
SCHEMA='''CREATE TABLE IF NOT EXISTS articles(id TEXT PRIMARY KEY,title TEXT,doi TEXT,pmcid TEXT,status TEXT,payload TEXT); CREATE TABLE IF NOT EXISTS attempts(id INTEGER PRIMARY KEY,article_id TEXT,created_at TEXT,status TEXT,payload TEXT);'''
def prepare():
 BASE.mkdir(exist_ok=True);c=sqlite3.connect(BASE/'acquisition.sqlite3');c.executescript(SCHEMA)
 docs=json.loads((ROOT/'docs/complementary_retrieval/documents_with_journal_expansion.json').read_text());local={}
 for f in (ROOT/'docs').rglob('PMC*.xml'):
  if f.stem not in local:local[f.stem]=f
 counts=dict(total=len(docs),with_pmcid=0,with_doi=0,existing_local_xml=0)
 with c:
  for item in docs:
   d=item['document'];ids=d.get('identifiers',{});pmcid=ids.get('pmcid');doi=ids.get('doi');counts['with_pmcid']+=bool(pmcid);counts['with_doi']+=bool(doi)
   artifact=local.get(pmcid);counts['existing_local_xml']+=bool(artifact)
   payload=dict(document=d,source_records=item.get('source_records',[]),existing_xml=dict(path=str(artifact.relative_to(ROOT)),sha256=hashlib.sha256(artifact.read_bytes()).hexdigest()) if artifact else None)
   c.execute('INSERT OR IGNORE INTO articles VALUES (?,?,?,?,?,?)',(d['id'],d['title'],doi,pmcid,'pending_si_choice',json.dumps(payload,ensure_ascii=False)))
 c.close();(BASE/'preparation.json').write_text(json.dumps(counts,ensure_ascii=False,indent=2));print(json.dumps(counts,ensure_ascii=False));return counts

def run(si,limit):
 if si is None:raise ValueError('SI choice is required before downloads')
 downloader=Path('/Users/hukairui/.codex/skills/nature-downloader/scripts/batch_download.mjs');node=shutil.which('node')
 if not node:raise RuntimeError('Node.js unavailable')
 c=sqlite3.connect(BASE/'acquisition.sqlite3');c.row_factory=sqlite3.Row
 choice='--si' if si else '--no-si';(BASE/'batch_choice.json').write_text(json.dumps(dict(include_si=si,confirmed_by='user',scope='3624-document corpus')))
 pending=c.execute("SELECT * FROM articles WHERE status IN ('pending_si_choice','pending','retryable_failure') ORDER BY CASE WHEN pmcid IS NOT NULL THEN 0 ELSE 1 END,id LIMIT ?",(limit,)).fetchall()
 for row in pending:
  out=BASE/'articles'/hashlib.sha256(row['id'].encode()).hexdigest()[:16];out.mkdir(parents=True,exist_ok=True)
  selector=['--dois',row['doi']] if row['doi'] else ['--title',row['title']]
  cmd=[node,str(downloader),*selector,'--open-access',choice,'--out',str(out)]
  try:
   proc=subprocess.run(cmd,capture_output=True,timeout=240);(out/'downloader.stdout.txt').write_bytes(proc.stdout);(out/'downloader.stderr.txt').write_bytes(proc.stderr)
   status='attempt_finished_requires_manifest_check' if proc.returncode==0 else 'retryable_failure'
  except subprocess.TimeoutExpired:status='retryable_failure'
  event=dict(output=str(out.relative_to(ROOT)),si=si,status=status,note='Read provider manifest to determine actual download success; process exit alone is not success.')
  with c:
   c.execute('UPDATE articles SET status=? WHERE id=?',(status,row['id']));c.execute('INSERT INTO attempts(article_id,created_at,status,payload) VALUES (?,?,?,?)',(row['id'],datetime.datetime.now(datetime.timezone.utc).isoformat(),status,json.dumps(event)))
  print(row['id'],status,flush=True)
 c.close()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--prepare',action='store_true');choice=p.add_mutually_exclusive_group();choice.add_argument('--si',action='store_true');choice.add_argument('--no-si',action='store_true');p.add_argument('--limit',type=int,default=3624);a=p.parse_args()
 if a.prepare:prepare()
 else:run(True if a.si else False if a.no_si else None,a.limit)
