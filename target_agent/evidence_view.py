"""Read-only result projections: compact chat summary and expandable source cards."""
import json
import re
import sqlite3
from pathlib import Path

ROLES={'driver_dependency':'驱动依赖','susceptibility_mechanism':'易感机制','synthetic_lethal_partner':'合成致死伙伴','delivery_antigen':'递送抗原','regulatory_rna':'调控RNA','unclassified':'待核验候选'}

def load_cards(root,db_path=None):
    root=Path(root)
    result=json.loads((root/'result.json').read_text())
    sources=json.loads((root/'sources.json').read_text()) if (root/'sources.json').exists() else {}
    observations={}
    # Prefer immutable per-run snapshot; historical fallback is read-only.
    if (root/'observations.json').exists():
        observations={o['id']:o for o in json.loads((root/'observations.json').read_text())}
    elif db_path and Path(db_path).exists():
        conn=sqlite3.connect('file:'+str(Path(db_path).resolve())+'?mode=ro',uri=True)
        try:
            for f in result.get('findings',[]):
                for oid in f.get('observation_ids',[]):
                    row=conn.execute('SELECT payload FROM observations WHERE id=?',(oid,)).fetchone()
                    if row: observations[oid]=json.loads(row[0])
        finally: conn.close()
    cards=[]
    for f in result.get('findings',[]):
        evidence=[]
        for sid in f.get('source_ids',[]):
            d=sources.get('documents',{}).get(sid)
            if d:
                ids=d.get('identifiers',{})
                url=('https://pubmed.ncbi.nlm.nih.gov/'+str(ids['pmid'])+'/') if ids.get('pmid') else ('https://doi.org/'+ids['doi'] if ids.get('doi') else None)
                related=[o for oid,o in observations.items() if oid in f.get('observation_ids',[]) and o.get('document')==sid and o.get('subject')==f['candidate_id']]
                evidence.append({'source_id':sid,'kind':'literature','title':d.get('title',sid),'url':url,'access_level':d.get('access_level','unknown'),'abstract':re.sub('<[^>]*>',' ',d.get('abstract') or ''),'year':d.get('year'),'publication_types':d.get('publication_types',{}),'retraction_status':d.get('retraction_status','unknown'),'observations':related})
            else:
                source=sources.get('other_sources',{}).get(sid)
                evidence.append({'source_id':sid,'kind':'database' if source else 'unresolved','title':source.get('provider',sid) if source else sid,'record':source,'observations':[]})
        cards.append({'finding':f,'evidence':evidence,'review_status':'pending','counts':{'sources':len(evidence),'located_observations':sum(len(e['observations']) for e in evidence)}})
    return result,cards

def chat_summary(result,cards,status):
    lines=['### 靶点调查结果',f'本次整理 **{len(cards)} 个候选** · '+('调查未完整完成' if status!='completed' else '已提交报告')+' · 待科学审核']
    if not cards: lines.append('当前没有可展示的候选。请查看执行记录与证据缺口；这不代表不存在相关靶点。')
    for card in cards:
        f=card['finding']; text=f['conclusion']
        brief=re.split(r'(?<=[。！？])',text)[0][:240]
        lines+=['\n**'+f.get('candidate_label',f['candidate_id'])+'** · '+ROLES.get(f['role'],f['role']),brief,f"\n来源 {card['counts']['sources']} 条；已定位观察 {card['counts']['located_observations']} 条；干预方向：{f['direction']}。"]
    if result.get('gaps'):
        lines+=['\n**主要缺口**',*['- '+g for g in result['gaps'][:3]]]
    lines+=['\n下方展开候选，可查看文章标题、摘要、已定位关键句和证据边界。来源数量不是独立实验数量，也不是质量分数。']
    return '\n'.join(lines)

def show_cards(st,cards,key_prefix):
    for i,card in enumerate(cards):
        f=card['finding']
        with st.expander(f.get('candidate_label',f['candidate_id'])+' · 查看证据卡'):
            st.markdown('**结论（模型整理，待审核）**')
            st.write(f['conclusion'])
            st.caption('角色：'+ROLES.get(f['role'],f['role'])+' · 干预方向：'+f['direction'])
            st.write('限制：'+f['limitations']); st.write('下一步：'+f['next_experiment'])
            for j,e in enumerate(card['evidence']):
                with st.container(border=True):
                    st.markdown('**'+e['title']+'**')
                    st.caption(e['source_id']+' · '+('文献' if e['kind']=='literature' else '数据库记录'))
                    if e['kind']=='literature':
                        if e.get('url'): st.link_button('原始来源',e['url'])
                        st.caption(f"访问层级：{e['access_level']} · 撤稿检查：{e['retraction_status']} · 年份：{e.get('year') or '未知'}")
                        if e['observations']:
                            for o in e['observations']:
                                left,right=st.columns([1,1.4])
                                with left:
                                    st.caption('尚未取得已核验结果图')
                                    st.markdown('**原文关键句**'); st.write(o['excerpt'])
                                    st.write('定位',o['locator'])
                                with right:
                                    st.write('关系：'+o['predicate']+' · 来源类型：'+o['origin'])
                                    st.write('实验方法',o.get('method')); st.write('研究背景',o.get('context'))
                                    st.write('效应',o.get('effect','未结构化提取'))
                                    st.write('局限',o.get('limitations'))
                                    st.caption('逐字摘录已校验不等于科学审核完成。')
                        else:
                            st.caption('来源级线索：尚无该候选的逐字定位实验观察，不标为已验证证据。')
                        if e.get('abstract'):
                            st.markdown('**摘要**'); st.write(e['abstract'])
                        st.write('文献类型',e.get('publication_types'))
                    elif e.get('record'):
                        st.caption('数据库支持记录，需进一步核对适用背景；关联分数不是疗效概率。')
                        st.json(e['record'],expanded=False)
                    else: st.warning('来源未解析，请核对运行产物。')
            st.download_button('下载该候选证据 JSON',json.dumps(card,ensure_ascii=False,indent=2),file_name=f'candidate-{i+1}.json',key=f'{key_prefix}-card-{i}')
