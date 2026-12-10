"""HGNC-indexed literature mentions. A mention is never a verified target claim."""
import argparse,csv,datetime,hashlib,json,re,sqlite3
from pathlib import Path
from html import unescape
from .evidence_db import is_retracted
SCHEMA='''
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS entities(id TEXT PRIMARY KEY,symbol TEXT,name TEXT,locus_type TEXT,payload TEXT);
CREATE TABLE IF NOT EXISTS documents(id TEXT PRIMARY KEY,title TEXT,abstract TEXT,journal TEXT,year TEXT,payload TEXT);
CREATE TABLE IF NOT EXISTS mentions(document_id TEXT REFERENCES documents(id),entity_id TEXT REFERENCES entities(id),surface TEXT,field TEXT,sentence TEXT,match_kind TEXT,status TEXT,PRIMARY KEY(document_id,entity_id,surface,field));
CREATE INDEX IF NOT EXISTS mentions_entity ON mentions(entity_id);
CREATE TABLE IF NOT EXISTS reviews(document_id TEXT,entity_id TEXT,decision TEXT,note TEXT,reviewer TEXT,created_at TEXT);
CREATE TABLE IF NOT EXISTS builds(id INTEGER PRIMARY KEY,payload TEXT);
'''
COMMON={'AND','FOR','NOT','WITH','WAS','SET','REST','CAT','MET','KIT','RET','AR','ER','PR','HR','IF','AS','OR','SCT','CLOCK','IMPACT','CAMP','MARCH','COIL','COPE','CAST','CELL','SARS','AIRE','STAR'}
def connect(path):
 c=sqlite3.connect(path);c.row_factory=sqlite3.Row;c.executescript(SCHEMA);return c
def build(corpus,reference,db_path):
 corpus,reference,db_path=map(Path,(corpus,reference,db_path));db_path.parent.mkdir(parents=True,exist_ok=True)
 with reference.open() as f:rows=list(csv.DictReader(f,delimiter='\t'))
 entities={};symbols={};aliases={};names={}
 for r in rows:
  if r['status']!='Approved':continue
  rid=r['hgnc_id'];entities[rid]=r;symbols[r['symbol']]=rid
  for a in r['alias_symbol'].split('|')+r['prev_symbol'].split('|'):
   if a and len(a)>=4:aliases.setdefault(a,set()).add(rid)
  if len(r['name'])>=12:names.setdefault(r['name'].lower(),set()).add(rid)
 name_buckets={}
 for name in names:name_buckets.setdefault(name.split()[0],[]).append(name)
 c=connect(db_path);docs=json.loads(corpus.read_text());matches=0;excluded=0;unmatched=0
 with c:
  # Rebuild only derived indexes; preserve append-only reviewer decisions.
  c.execute('DELETE FROM mentions');c.execute('DELETE FROM documents');c.execute('DELETE FROM entities')
  c.executemany('INSERT INTO entities VALUES (?,?,?,?,?)',[(rid,r['symbol'],r['name'],r['locus_type'],json.dumps(r,ensure_ascii=False)) for rid,r in entities.items()])
  for item in docs:
   d=item['document'];rid=d['id']
   if is_retracted(d):excluded+=1;continue
   c.execute('INSERT INTO documents VALUES (?,?,?,?,?,?)',(rid,d['title'],d.get('abstract') or '',str(d.get('journal') or ''),str(d.get('year') or ''),json.dumps(item,ensure_ascii=False)))
   found=False
   for field in ['title','abstract']:
    text=unescape(re.sub('<[^>]+>',' ',d.get(field) or ''));seen=set()
    for sentence in re.split(r'(?<=[.!?])\s+|\n+',text):
     candidates=[]
     for token in set(re.findall(r'(?<![A-Za-z0-9])(?:[A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)*)(?![A-Za-z0-9])',sentence)):
      if token in symbols:
       status='ambiguous_short_or_common_symbol' if len(token)<=3 or token in COMMON else 'exact_symbol_mention_pending_review'
       candidates.append((symbols[token],token,'approved_symbol',status))
      elif token in aliases:
       for eid in aliases[token]:candidates.append((eid,token,'alias','alias_mapping_pending_review' if len(aliases[token])==1 else 'ambiguous_alias'))
     for mi in re.finditer(r'\b(?:hsa-)?miR[- ]?(\d+[a-z]?)(?:-(\d+))?(?:-(5p|3p))?\b',sentence,re.I):
      sym='MIR'+mi.group(1).upper()+(('-'+mi.group(2)) if mi.group(2) else '')
      if sym in symbols:candidates.append((symbols[sym],mi.group(),'mature_mirna_to_gene_candidate','rna_identity_pending_arm_locus_species_review'))
     # Full names only matched when a name's first word exists; exact string, no semantic inference.
     lower=sentence.lower()
     candidate_names={name for word in set(lower.split()) for name in name_buckets.get(word,[])}
     for name in candidate_names:
      if re.search(r'(?<![a-z0-9])'+re.escape(name)+r'(?![a-z0-9])',lower):
       for eid in names[name]:candidates.append((eid,name,'approved_name','exact_name_mention_pending_species_review'))
     for eid,surface,kind,status in candidates:
      k=(eid,surface,field)
      if k in seen:continue
      seen.add(k);found=True;matches+=1
      c.execute('INSERT OR IGNORE INTO mentions VALUES (?,?,?,?,?,?,?)',(rid,eid,surface,field,sentence,kind,status))
   if not found:unmatched+=1
  summary=dict(created_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),documents=c.execute('SELECT count(*) FROM documents').fetchone()[0],grouped_entities=c.execute('SELECT count(DISTINCT entity_id) FROM mentions').fetchone()[0],mention_rows=c.execute('SELECT count(*) FROM mentions').fetchone()[0],unmatched_documents=unmatched,excluded=excluded,corpus=str(corpus.resolve()),corpus_sha256=hashlib.sha256(corpus.read_bytes()).hexdigest(),hgnc_sha256=hashlib.sha256(reference.read_bytes()).hexdigest(),reference_url='https://storage.googleapis.com/public-download-files/hgnc/tsv/tsv/hgnc_complete_set.txt',identity_scope='HGNC human reference; article species not inferred',scientific_status='mentions_only_not_support',limitations=['Exact symbols may match abbreviations; all associations need review.','Aliases and mature miRNA mappings are candidates, not resolved biology.','Missing mentions do not prove absent genes; circRNAs and unmapped RNA names need additional registries.','No causal claims, ranking, intervention direction or independent-study counts inferred.'])
  c.execute('INSERT INTO builds(payload) VALUES (?)',(json.dumps(summary,ensure_ascii=False),))
 c.close();return summary
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--corpus',required=True);p.add_argument('--reference',required=True);p.add_argument('--db',required=True);a=p.parse_args();print(json.dumps(build(a.corpus,a.reference,a.db),ensure_ascii=False,indent=2))
