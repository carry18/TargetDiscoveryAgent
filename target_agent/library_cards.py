"""Versioned evidence-card projections with explicit extraction and review boundaries."""
import datetime,hashlib,json,re,sqlite3
from html import unescape
from pathlib import Path
SCHEMA='''
CREATE TABLE IF NOT EXISTS evidence_cards(id TEXT PRIMARY KEY,entity_id TEXT,document_id TEXT,stage TEXT,payload TEXT);
CREATE INDEX IF NOT EXISTS card_entity ON evidence_cards(entity_id);
CREATE INDEX IF NOT EXISTS card_document ON evidence_cards(document_id);
CREATE TABLE IF NOT EXISTS card_builds(id INTEGER PRIMARY KEY,payload TEXT);
'''
FIELDS=['disease_context','species','model','intervention','direction','control','readout','effect','replicates','statistics','support_or_refutation','independence_group']
def digest(value):return hashlib.sha256(value.encode()).hexdigest()
def source_url(doc):
 ids=doc.get('identifiers',{})
 return ('https://doi.org/'+ids['doi'] if ids.get('doi') else 'https://pubmed.ncbi.nlm.nih.gov/'+str(ids['pmid'])+'/' if ids.get('pmid') else doc.get('source_url'))
def build_cards(root,db_path):
 root=Path(root);conn=sqlite3.connect(db_path);conn.row_factory=sqlite3.Row;conn.executescript(SCHEMA)
 out=root/'output/library_cards';out.mkdir(parents=True,exist_ok=True);cards=[]
 docs=conn.execute('SELECT * FROM documents ORDER BY id').fetchall()
 for row in docs:
  item=json.loads(row['payload']);doc=item['document'];byentity={}
  for m in conn.execute('SELECT m.*,e.symbol,e.name,e.locus_type FROM mentions m JOIN entities e ON e.id=m.entity_id WHERE document_id=? ORDER BY entity_id,field,surface',(row['id'],)):
   byentity.setdefault(m['entity_id'],[]).append(dict(m))
  for eid,ms in (byentity.items() if byentity else [(None,[])]):
   evidence=[]
   for m in ms:
    text=unescape(re.sub('<[^>]+>',' ',doc.get(m['field']) or ''));offset=text.find(m['sentence'])
    if offset<0:raise ValueError('quotation not locatable: '+row['id'])
    evidence.append(dict(excerpt=m['sentence'],field=m['field'],surface=m['surface'],offset=offset,offset_unit='unicode_char_in_html_stripped_unescaped_field',field_sha256=digest(text),match_kind=m['match_kind'],identity_status=m['status']))
   symbol=ms[0]['symbol'] if ms else None;cardid='CARD:'+digest((eid or 'UNALIGNED')+'|'+row['id'])[:24]
   missing=list(FIELDS);types=str(doc.get('publication_types','')).lower()
   source_kind='preprint' if 'preprint' in types else 'review' if 'review' in types else 'unclassified_publication'
   card=dict(schema_version='evidence-card-1.0',id=cardid,stage='mention_only' if eid else 'unaligned_source',entity=dict(id=eid,symbol=symbol,name=ms[0]['name'],locus_type=ms[0]['locus_type']) if ms else None,document_id=row['id'],headline=f"{symbol} 在该文献中被提及；具体作用与证据关系待核验。" if symbol else '该文献尚未对齐标准基因／RNA，需核查研究主体。',source=dict(title=row['title'],journal=row['journal'] or None,year=row['year'] or None,identifiers=doc.get('identifiers',{}),url=source_url(doc),publication_types=doc.get('publication_types'),source_kind=source_kind,access_level='abstract' if doc.get('abstract') else 'metadata',retraction_status=doc.get('retraction_status','unknown'),source_records=item.get('source_records',[])),evidence=evidence,figure=None,experiment={k:None for k in FIELDS},missing_fields=missing,limitations=['标题/摘要中的提及不证明作用、干预效果或研究主体。','物种、疾病亚型与独立性尚未核查。','未自动提取全文图表，不以期刊或篇数替代证据强度。'],review=dict(scientific_status='pending',human_review_status='pending',extraction_method='deterministic_text_mention_projection'),assessed_support=False)
   cards.append(card)
 # Import the existing pilot only with content-pinned local sources; no inferred target claims.
 figure_path=root/'output/evidence_cards/EGFR-Figure5-evidence-card.json'
 if figure_path.exists():
  pilot=json.loads(figure_path.read_text());asset=pilot['assets']['figure'];full=pilot['assets']['full_text']
  for a in (asset,full):
   path=(root/a['path']).resolve()
   if not path.is_relative_to(root.resolve()) or hashlib.sha256(path.read_bytes()).hexdigest()!=a['sha256']:raise ValueError('pilot artifact mismatch')
  exp=pilot['experiment'];s=pilot['source'];entity=conn.execute("SELECT id,symbol,name,locus_type FROM entities WHERE symbol='EGFR'").fetchone()
  cards.append(dict(schema_version='evidence-card-1.0',id=pilot['id'],stage='fulltext_figure_draft',entity=dict(entity),document_id=s['pmcid'],headline=pilot['headline']['conclusion'],source=dict(title=s['title'],journal=s['journal'],year=s['year'],identifiers=dict(doi=s['doi'],pmcid=s['pmcid']),url=s['article_url'],publication_types=['Journal Article'],source_kind='original_study_pilot',access_level='full_text',retraction_status='unknown',source_records=[dict(artifact=str(figure_path.relative_to(root)))]),evidence=[dict(excerpt=pilot['source_evidence']['paragraph'],field='full_text',locator=pilot['source_evidence']['locator'],artifact=full,identity_status='pilot_subject_context_draft')],figure=asset,experiment=dict(disease_context=pilot['target_claim']['context'],species=None,model=exp['models'],intervention=exp['intervention'],direction=exp['intervention']['direction'],control=exp['control'],readout=exp['readout'],effect=pilot['observation'],replicates=exp['replication'],statistics=None,support_or_refutation=pilot['assessment']['relation'],independence_group=None),missing_fields=['species','statistics','independence_group'],limitations=pilot['assessment']['limitations']+[pilot['headline']['boundary']],review=dict(scientific_status='draft',human_review_status='pending',extraction_method='existing_source_grounded_pilot_not_new_extraction'),assessed_support=False))
 summary=dict(created_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),cards=len(cards),corpus_documents=len(docs),entity_document_cards=sum(c['stage']=='mention_only' for c in cards),unaligned_source_cards=sum(c['stage']=='unaligned_source' for c in cards),fulltext_figure_drafts=sum(c['stage']=='fulltext_figure_draft' for c in cards),human_approved=0,schema_version='evidence-card-1.0',note='Structural organization completed; experimental extraction and scientific review pending.')
 with conn:
  conn.execute('DELETE FROM evidence_cards')
  conn.executemany('INSERT INTO evidence_cards VALUES (?,?,?,?,?)',[(c['id'],c['entity']['id'] if c['entity'] else None,c['document_id'],c['stage'],json.dumps(c,ensure_ascii=False)) for c in cards])
  conn.execute('INSERT INTO card_builds(payload) VALUES (?)',(json.dumps(summary,ensure_ascii=False),))
 with (out/'cards.jsonl').open('w') as f:
  for card in cards:f.write(json.dumps(card,ensure_ascii=False)+'\n')
 (out/'manifest.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2));conn.close();return summary

def show_card(st,card,root):
 st.markdown('**'+card['headline']+'**');s=card['source']
 st.caption(' · '.join([str(s.get('journal') or '期刊待补齐'),str(s.get('year') or '年份未知'),{'mention_only':'原文提及卡','unaligned_source':'未对齐来源卡','fulltext_figure_draft':'全文图文草稿'}[card['stage']],'人工审核：待审核']))
 left,right=st.columns([1.1,1])
 with left:
  figure=card.get('figure')
  if figure:
   path=(Path(root)/figure['path']).resolve()
   if path.is_relative_to(Path(root).resolve()) and path.exists() and hashlib.sha256(path.read_bytes()).hexdigest()==figure['sha256']:
    st.image(str(path),caption=figure.get('label','原文图片'))
   else:st.warning('图片文件或内容校验不通过，暂不展示。')
  else:
   from .fulltext_view import source_figures
   figures=[f for f in source_figures(root,card['document_id']) if f.get('matched_images')]
   if figures:
    selected=st.selectbox('本文图表（与当前基因结论的关系待核查）',range(len(figures)),format_func=lambda i:figures[i].get('label') or figures[i].get('id') or str(i),key='figure-'+card['id'])
    fig=figures[selected];asset=fig['matched_images'][0];path=(Path(root)/asset['path']).resolve()
    if path.is_relative_to(Path(root).resolve()) and path.exists() and hashlib.sha256(path.read_bytes()).hexdigest()==asset['sha256']:
     st.image(str(path),caption=fig.get('label') or '原文图片');st.write(fig.get('caption',''))
   else:st.caption('关键图片仍在获取；以下显示可定位原文。')
  for ev in card['evidence'][:4]:
   st.markdown('**'+{'title':'标题','abstract':'摘要','full_text':'全文'}.get(ev['field'],ev['field'])+'原句**');st.write(ev['excerpt'])
   st.caption(ev.get('identity_status','待审核'))
  if not card['evidence']:st.info('暂无基因定位原句，需先对齐实体。')
 with right:
  labels={'disease_context':'疾病背景','species':'物种','model':'实验模型','intervention':'干预','direction':'干预方向','control':'对照','readout':'表型读出','effect':'效应','replicates':'重复','statistics':'统计','support_or_refutation':'支持／反对','independence_group':'研究独立性'}
  for k,label in labels.items():
   value=card['experiment'].get(k);st.markdown('**'+label+'**')
   if value is None:st.caption('待提取／未核验')
   elif isinstance(value,(dict,list)):st.json(value,expanded=False)
   else:st.write(value)
 st.write('主要局限：'+'；'.join(card['limitations']));st.caption('撤稿检查：'+s.get('retraction_status','unknown')+'（未知不代表通过）')
 if s.get('url'):st.link_button('打开原始来源',s['url'],key='source-'+card['id'])
 from .fulltext_view import show_source_assets
 show_source_assets(st,root,card['document_id'],card['id'])
 with st.expander('来源定位、字段缺口与后台记录'):st.json(card)
 st.download_button('下载证据卡 JSON',json.dumps(card,ensure_ascii=False,indent=2),file_name=card['id'].replace(':','_')+'.json',mime='application/json',key='card-'+card['id'])
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--root',default='.');a=p.parse_args();root=Path(a.root).resolve();print(json.dumps(build_cards(root,root/'data/gene_library.sqlite3'),ensure_ascii=False,indent=2))
