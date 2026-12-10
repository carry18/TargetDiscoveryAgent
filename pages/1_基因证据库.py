"""Gene-indexed discovery library; SQLite remains authoritative."""
import json,sqlite3
from pathlib import Path
import streamlit as st
ROOT=Path(__file__).resolve().parents[1]
st.set_page_config(page_title='基因证据库',page_icon='🧬',layout='wide')
st.title('基因证据库')
st.caption('从基因与 RNA 出发查阅文献；当前关联来自标题和摘要提及，均待科学审核。')
st.markdown('[← 返回研究对话](/)')
path=ROOT/'data/gene_library.sqlite3'
if not path.exists():st.info('索引尚未构建。');st.stop()
c=sqlite3.connect(path);c.row_factory=sqlite3.Row
build=c.execute('SELECT payload FROM builds ORDER BY id DESC LIMIT 1').fetchone()
if not build:st.info('正在构建首版索引，请稍后刷新。');st.stop()
meta=json.loads(build[0]);a,b,d=st.columns(3);a.metric('文献',meta['documents']);b.metric('基因 / RNA 分组',meta['grouped_entities']);d.metric('尚未匹配文献',meta['unmatched_documents'])
from target_agent.library_cards import show_card
has_cards=c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='evidence_cards'").fetchone()
mode=st.radio('浏览方式',['基因 / RNA 分组','未对齐文献','全文采集进度'],horizontal=True)
if mode=='全文采集进度':
 from target_agent.fulltext_view import show_progress
 show_progress(st,ROOT);c.close();st.stop()
if mode=='未对齐文献':
 if not has_cards:st.info('证据卡尚未构建。');st.stop()
 search=st.text_input('搜索未对齐文献标题')
 items=c.execute("SELECT ec.payload FROM evidence_cards ec JOIN documents d ON d.id=ec.document_id WHERE ec.stage='unaligned_source' AND instr(lower(d.title),lower(?))>0 ORDER BY d.year DESC,d.title",(search,)).fetchall()
 st.write(f'未对齐来源卡：{len(items)} 张')
 page=st.number_input('页码',1,max(1,(len(items)+9)//10),1,key='unaligned_page')
 for row in items[(page-1)*10:page*10]:
  card=json.loads(row[0])
  with st.expander(card['source']['title']):show_card(st,card,ROOT)
 c.close();st.stop()
query=st.text_input('搜索标准符号、基因名称或 HGNC 编号',placeholder='例如 EGFR、MALAT1、MIR21')
include=st.checkbox('包含短符号及别名等歧义匹配',value=False)
where='' if include else " AND m.status NOT IN ('ambiguous_short_or_common_symbol','ambiguous_alias')"
rows=c.execute('SELECT e.id,e.symbol,e.name,e.locus_type,count(DISTINCT m.document_id) AS papers FROM entities e JOIN mentions m ON m.entity_id=e.id WHERE (instr(lower(e.symbol),lower(?))>0 OR instr(lower(e.name),lower(?))>0 OR e.id=?)'+where+' GROUP BY e.id ORDER BY papers DESC,e.symbol LIMIT 100',(query,query,query)).fetchall()
if not rows:st.info('没有匹配的分组；不代表该基因没有文献。');st.stop()
options={r['id']:dict(r) for r in rows};eid=st.selectbox('选择基因 / RNA',list(options),format_func=lambda i:f"{options[i]['symbol']} · {options[i]['papers']} 篇 · {options[i]['name']}")
e=options[eid];st.subheader(e['symbol']);st.write(e['name']+' · '+e['locus_type']);st.link_button('HGNC 标准实体',f'https://www.genenames.org/data/gene-symbol-report/#!/hgnc_id/{eid}')
mentions=c.execute('SELECT d.*,m.surface,m.field,m.sentence,m.match_kind,m.status FROM mentions m JOIN documents d ON d.id=m.document_id WHERE m.entity_id=?'+where+' ORDER BY d.year DESC,d.title',(eid,)).fetchall()
bydoc={}
for r in mentions:bydoc.setdefault(r['id'],[]).append(dict(r))
listtab,graphtab,audit=st.tabs(['证据卡片','Graphify 关系图','来源与限制'])
with listtab:
 st.caption('完整字段已统一；未提取字段保留为空，原文提及不能直接晋级为实验支持。')
 if not has_cards:
  st.info('证据卡尚未构建。')
 else:
  card_rows=c.execute("SELECT stage,payload FROM evidence_cards WHERE entity_id=? ORDER BY CASE WHEN stage='fulltext_figure_draft' THEN 0 ELSE 1 END,document_id",(eid,)).fetchall()
  cards=[json.loads(r['payload']) for r in card_rows]
  if not include:
   cards=[card for card in cards if card['stage']=='fulltext_figure_draft' or any(ev.get('identity_status') not in ('ambiguous_short_or_common_symbol','ambiguous_alias') for ev in card['evidence'])]
  st.write(f'当前分组 {len(cards)} 张卡；全文图文草稿 {sum(card["stage"]=="fulltext_figure_draft" for card in cards)} 张')
  page=st.number_input('证据卡页码',1,max(1,(len(cards)+9)//10),1,key='page_'+eid)
  for card in cards[(page-1)*10:page*10]:
   with st.expander(card['source']['title']+' · '+str(card['source'].get('year') or '年份未知'),expanded=card['stage']=='fulltext_figure_draft'):
    show_card(st,card,ROOT)
  st.download_button('下载当前分组全部证据卡',json.dumps(cards,ensure_ascii=False,indent=2),file_name=e['symbol']+'-cards.json',mime='application/json')
with graphtab:
 st.caption('派生导航图：基因与论文连接仅表示提及。展示最多50篇；数据库保留完整记录。')
 from target_agent.gene_graph import graph_payload,render_graph
 payload=graph_payload(c,eid,include,limit=50)
 try:
  html=render_graph(payload,ROOT/'output/gene_graphs'/eid.replace(':','_'))
  st.components.v1.html(html,height=720,scrolling=True)
 except Exception as exc:st.warning('图形生成暂不可用：'+type(exc).__name__)
 st.download_button('下载 Graphify 输入 JSON',json.dumps(payload,ensure_ascii=False,indent=2),file_name=e['symbol']+'-graph.json',mime='application/json')
with audit:
 st.json(meta);st.write('HGNC 确认的是标准实体名称，不是论文中的物种、实验主体或靶点有效性。miRNA 成熟体到基因位点的映射仍待核查。没有匹配的文献仍保存在数据库。')
c.close()
