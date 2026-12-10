"""Local auditable evidence registry. python -m target_agent.evidence_db --help."""
import argparse
import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from .http import HTTPClient

SCHEMA = '''
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS resources(id TEXT PRIMARY KEY, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS entities(id TEXT PRIMARY KEY, kind TEXT NOT NULL, label TEXT NOT NULL, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS documents(id TEXT PRIMARY KEY, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS observations(id TEXT PRIMARY KEY, subject TEXT NOT NULL REFERENCES entities(id), object TEXT REFERENCES entities(id), document TEXT NOT NULL REFERENCES documents(id), predicate TEXT NOT NULL, origin TEXT NOT NULL, independence_group TEXT NOT NULL, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS imports(id INTEGER PRIMARY KEY, created_at TEXT NOT NULL, sha256 TEXT NOT NULL UNIQUE, origin TEXT NOT NULL, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, created_at TEXT NOT NULL, action TEXT NOT NULL, payload TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS observation_subject ON observations(subject);
CREATE INDEX IF NOT EXISTS observation_document ON observations(document);
'''
RESOURCES = [
    ('rnacentral','RNAcentral','https://rnacentral.org/','identity'),
    ('mirbase','miRBase','https://www.mirbase.org/','identity'),
    ('mirgenedb','MirGeneDB','https://mirgenedb.org/','identity'),
    ('mirtarbase','miRTarBase','https://mirtarbase.cuhk.edu.cn/','interaction'),
    ('tarbase','DIANA-TarBase',None,'interaction'),
    ('hmdd','HMDD',None,'disease_association'),
    ('encori','ENCORI',None,'binding'),
    ('targetscan','TargetScan','https://www.targetscan.org/','prediction'),
    ('europepmc','Europe PMC','https://europepmc.org/','literature'),
]
KINDS = {'gene','protein','transcript','mirna','circrna','other_ncrna','disease'}
PREDICATES = {'binds','regulates_rna','regulates_protein','associated_with','mediates_phenotype','perturbation_effect'}

def dump(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)

def now():
    return datetime.now(timezone.utc).isoformat()

def require(value, fields):
    for field in fields:
        if not value.get(field):
            raise ValueError('missing field: '+field)

def is_retracted(document):
    """Exclude explicit retractions; unknown status is not proof of clearance."""
    types = document.get('publication_types', document.get('publication_type', []))
    if isinstance(types, dict):
        types = types.get('pubType', [])
    if isinstance(types, str):
        types = [types]
    title = document.get('title', '').strip().lower()
    return (document.get('retraction_status') in {'flagged', 'retracted', 'retraction_notice'}
            or any('retract' in str(t).lower() for t in (types or []))
            or title.startswith(('[retracted]', 'retraction:', 'retraction notice:',
                                 'statement of retraction:', 'statement of retraction :')))

class EvidenceDB:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        with self.conn:
            for rid, name, url, role in RESOURCES:
                record = dict(id=rid,name=name,url=url,role=role,access='online_search' if rid=='europepmc' else 'manual_import',integration_status='implemented' if rid=='europepmc' else 'not_connected',license_status='check_before_bulk_use',version=None)
                self.conn.execute('INSERT OR IGNORE INTO resources VALUES (?,?)',(rid,dump(record)))

    def close(self):
        self.conn.close()

    def _put(self, table, rid, payload, extra=()):
        old=self.conn.execute(f'SELECT payload FROM {table} WHERE id=?',(rid,)).fetchone()
        encoded=dump(payload)
        if old:
            if old['payload']!=encoded:
                raise ValueError(f'conflicting immutable {table} id: {rid}; use a new version ID')
            return
        values=(rid,*extra,encoded)
        self.conn.execute(f'INSERT INTO {table} VALUES ({",".join("?" for _ in values)})',values)

    def ingest(self, bundle, origin='manual'):
        if bundle.get('schema_version')!='1.0':
            raise ValueError('schema_version must be 1.0')
        if set(bundle)-{'schema_version','entities','documents','observations'}:
            raise ValueError('unknown bundle fields')
        encoded=dump(bundle)
        digest=hashlib.sha256(encoded.encode()).hexdigest()
        with self.conn:
            if self.conn.execute('SELECT 1 FROM imports WHERE sha256=?',(digest,)).fetchone():
                return {'duplicate':True,'sha256':digest}
            for e in bundle.get('entities',[]):
                require(e,['id','kind','label','taxon_id','identifiers'])
                if e['kind'] not in KINDS: raise ValueError('invalid entity kind')
                if e['kind']=='mirna':
                    require(e,['maturation','arm','identity_status'])
                    if e['maturation'] not in ('mature','precursor','unknown') or e['arm'] not in ('5p','3p','unknown','not_applicable'): raise ValueError('invalid miRNA identity')
                self._put('entities',e['id'],e,(e['kind'],e['label']))
            for d in bundle.get('documents',[]):
                require(d,['id','title','identifiers','access_level','retraction_status'])
                if is_retracted(d): raise ValueError('excluded retracted document or retraction notice: '+d['id'])
                if d['access_level'] not in ('metadata','abstract','full_text'): raise ValueError('invalid access_level')
                if d['retraction_status'] not in ('unknown','flagged','checked_no_notice'): raise ValueError('invalid retraction_status')
                self._put('documents',d['id'],d)
            for raw in bundle.get('observations',[]):
                o=dict(raw)
                require(o,['id','subject','document','predicate','origin','independence_group','locator','excerpt','context','method','resource_refs'])
                if o['predicate'] not in PREDICATES: raise ValueError('invalid predicate')
                if o['origin'] not in ('experimental','predicted','curated_summary'): raise ValueError('invalid origin')
                if o.get('human_review_status','pending')!='pending': raise ValueError('imports cannot assert human review')
                if o.get('direction','unknown') not in ('increase','decrease','mixed','unknown'): raise ValueError('invalid measured direction')
                for ref in o['resource_refs']:
                    if not self.conn.execute('SELECT 1 FROM resources WHERE id=?',(ref,)).fetchone(): raise ValueError('unknown resource: '+ref)
                o['human_review_status']='pending'
                o['scientific_status']='unreviewed'
                o['provenance_status']='source_registered_not_verified'
                self._put('observations',o['id'],o,(o['subject'],o.get('object'),o['document'],o['predicate'],o['origin'],o['independence_group']))
            self.conn.execute('INSERT INTO imports(created_at,sha256,origin,payload) VALUES (?,?,?,?)',(now(),digest,origin,encoded))
            self.conn.execute('INSERT INTO events(created_at,action,payload) VALUES (?,?,?)',(now(),'import',dump({'sha256':digest,'origin':origin})))
        return {'duplicate':False,'sha256':digest,'observations':len(bundle.get('observations',[]))}

    def search(self, query='', origin=None):
        # Literal substring matching: user %/_ are not SQL wildcards.
        sql='SELECT payload FROM observations WHERE instr(lower(payload),lower(?))>0'
        args=[query]
        if origin: sql+=' AND origin=?'; args.append(origin)
        return [json.loads(r[0]) for r in self.conn.execute(sql,args)]

    def export(self):
        return {'schema_version':'1.0','exported_at':now(),'resources':[json.loads(r[0]) for r in self.conn.execute('SELECT payload FROM resources ORDER BY id')], **{t:[json.loads(r[0]) for r in self.conn.execute(f'SELECT payload FROM {t} ORDER BY id')] for t in ('entities','documents','observations')},'events':[dict(r) for r in self.conn.execute('SELECT * FROM events ORDER BY id')]}

    def literature(self, query, limit=20, cache='data/evidence-cache'):
        if not 1<=limit<=100: raise ValueError('limit must be 1..100')
        url='https://www.ebi.ac.uk/europepmc/webservices/rest/search?'+urlencode({'query':query,'format':'json','resultType':'core','pageSize':limit})
        envelope=HTTPClient(cache).get(url)
        docs=[]
        for r in envelope['data'].get('resultList',{}).get('result',[]):
            source=r.get('source','unknown'); accession=r['id']
            docs.append({'id':f'{source}:{accession}','title':r.get('title') or '[untitled]','identifiers':{'source':source,'accession':accession,'pmid':r.get('pmid'),'pmcid':r.get('pmcid'),'doi':r.get('doi')},'access_level':'abstract' if r.get('abstractText') else 'metadata','retraction_status':'unknown','abstract':r.get('abstractText'),'year':r.get('pubYear'),'journal':r.get('journalInfo',{}),'publication_types':r.get('pubTypeList',{}),'retrieved_at':envelope['retrieved_at'],'retrieval_url':url})
        # Preserve immutable canonical documents across repeated searches. Raw responses
        # and search events retain new retrieval provenance; refresh is not a revision merge.
        excluded=[d['id'] for d in docs if is_retracted(d)]
        docs=[d for d in docs if not is_retracted(d)]
        new_docs=[d for d in docs if not self.conn.execute('SELECT 1 FROM documents WHERE id=?',(d['id'],)).fetchone()]
        result=self.ingest({'schema_version':'1.0','documents':new_docs},origin='europepmc')
        with self.conn:
            self.conn.execute('INSERT INTO events(created_at,action,payload) VALUES (?,?,?)',(now(),'literature_search',dump({'query':query,'total_hits':envelope['data'].get('hitCount'),'returned':len(docs),'excluded_retractions':excluded,'url':url,'import_sha256':result['sha256']})))
        return {'documents':len(docs),'excluded_retractions':excluded,'total_hits':envelope['data'].get('hitCount'),'note':'retrieval leads only; no experimental evidence extracted'}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db',default='data/evidence.sqlite3')
    sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('init')
    sub.add_parser('resources')
    d=sub.add_parser('documents'); d.add_argument('query',nargs='?',default='')
    i=sub.add_parser('import'); i.add_argument('path')
    s=sub.add_parser('search'); s.add_argument('query',nargs='?',default=''); s.add_argument('--origin',choices=['experimental','predicted','curated_summary'])
    e=sub.add_parser('export'); e.add_argument('path')
    l=sub.add_parser('literature'); l.add_argument('query'); l.add_argument('--limit',type=int,default=20)
    a=p.parse_args(); db=EvidenceDB(a.db)
    try:
        if a.command=='init': result={'database':str(Path(a.db).resolve()),'status':'ready'}
        elif a.command=='resources': result=db.export()['resources']
        elif a.command=='documents': result=[json.loads(r[0]) for r in db.conn.execute('SELECT payload FROM documents WHERE instr(lower(payload),lower(?))>0',(a.query,))]
        elif a.command=='import': result=db.ingest(json.loads(Path(a.path).read_text()),origin=str(Path(a.path).resolve()))
        elif a.command=='search': result=db.search(a.query,a.origin)
        elif a.command=='literature': result=db.literature(a.query,a.limit)
        else:
            Path(a.path).write_text(json.dumps(db.export(),ensure_ascii=False,indent=2)); result={'export':str(Path(a.path).resolve())}
        print(json.dumps(result,ensure_ascii=False,indent=2))
    finally: db.close()

if __name__=='__main__': main()
