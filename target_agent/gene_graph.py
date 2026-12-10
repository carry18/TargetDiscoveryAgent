"""Derived Graphify visualization; SQLite carries authoritative mention records."""
import hashlib,html,json
from pathlib import Path

def graph_payload(conn,entity_id,include_ambiguous=False,limit=50):
 e=conn.execute('SELECT * FROM entities WHERE id=?',(entity_id,)).fetchone()
 if e is None:raise ValueError('unknown entity')
 where='' if include_ambiguous else " AND m.status NOT IN ('ambiguous_short_or_common_symbol','ambiguous_alias')"
 docs=conn.execute('SELECT DISTINCT d.id,d.title,d.year FROM mentions m JOIN documents d ON m.document_id=d.id WHERE m.entity_id=?'+where+' ORDER BY d.year DESC,d.title LIMIT ?',(entity_id,limit)).fetchall()
 nodes=[dict(id=entity_id,label=e['symbol'],type='gene',description=e['name'])];edges=[]
 for doc in docs:
  paper_id='paper:'+doc['id'];nodes.append(dict(id=paper_id,label=doc['title'],type='paper',document_id=doc['id']))
  rows=conn.execute('SELECT * FROM mentions m WHERE entity_id=? AND document_id=?'+where+' ORDER BY field,surface',(entity_id,doc['id'])).fetchall()
  for row in rows:
   mention_id='mention:'+hashlib.sha256((doc['id']+entity_id+row['surface']+row['field']).encode()).hexdigest()[:24]
   nodes.append(dict(id=mention_id,label=row['surface']+' · '+row['field'],type='mention',sentence=row['sentence'],status=row['status']))
   edges.extend([dict(source=entity_id,target=mention_id,relation='实体匹配 · 待审核',supports_target_claim=False),dict(source=mention_id,target=paper_id,relation='原文提及',supports_target_claim=False)])
 return dict(schema_version='gene-mentions-1.0',nodes=nodes,edges=edges,semantics='mentions_not_causal_support',paper_limit=limit)

def render_graph(payload,output_dir):
 import networkx as nx
 from graphify.export import to_html
 output_dir=Path(output_dir);output_dir.mkdir(parents=True,exist_ok=True)
 digest=hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()[:16];path=output_dir/(digest+'.html')
 if path.exists():return path.read_text()
 g=nx.DiGraph();communities={0:[],1:[],2:[]};type_ids={'gene':0,'mention':1,'paper':2}
 for n in payload['nodes']:
  g.add_node(n['id'],label=html.escape(n['label']),file_type=n['type'],source_file='',description=html.escape(n.get('sentence',n.get('description',''))))
  communities[type_ids[n['type']]].append(n['id'])
 for e in payload['edges']:g.add_edge(e['source'],e['target'],relation=e['relation'],confidence='AMBIGUOUS')
 to_html(g,communities,str(path),community_labels={0:'基因 / RNA',1:'待审核文本提及',2:'来源论文'})
 (output_dir/(digest+'.json')).write_text(json.dumps(payload,ensure_ascii=False,indent=2))
 return path.read_text()
