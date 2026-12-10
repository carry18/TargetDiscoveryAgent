"""In-app result pages backed by immutable run artifacts."""
import json
from urllib.parse import urlsplit
import streamlit as st
import pandas as pd


def show(root, decisions, evidence, reviews):
    plan = json.loads((root / 'plan.json').read_text())
    tabs = st.tabs(['研究总览', '文献与临床证据', '单细胞数据集', '执行审计', '完整图文报告'])
    with tabs[0]:
        if not any(r['eligible'] for r in reviews):
            st.warning('本次取得的是待核验检索线索，尚无通过审查的证据；不能据此判断靶点有效性。')
        st.dataframe([{k: d[k] for k in ('target','status','covered_dimensions','missing_dimensions','independent_source_groups')} for d in decisions], width='stretch')
        left, right = st.columns(2)
        with left:
            st.markdown('**各模块保存的线索数**')
            counts = pd.DataFrame([{'模块':k,'记录数':sum(e['kind']==k for e in evidence)} for k in ['literature','clinical_trial','single_cell','genetic','perturbation','safety']])
            st.bar_chart(counts.set_index('模块'))
        with right:
            st.markdown('**六维证据覆盖（通过规则审查）**')
            eligible = {r['evidence_id'] for r in reviews if r['eligible']}
            matrix = [{'候选':d['target'], **{k:sum(e['target']==d['target'] and e['kind']==k and e['id'] in eligible for e in evidence) for k in ['literature','clinical_trial','single_cell','genetic','perturbation','safety']}} for d in decisions]
            st.dataframe(matrix, width='stretch')
            st.caption('数值是记录数，不是疗效、成药概率或科学质量评分。')
        for d in decisions:
            with st.expander(d['target']+' · 证据缺口与下一步', expanded=True):
                for action in d['next_actions']:
                    st.write('• '+action)
    with tabs[1]:
        target = st.selectbox('筛选候选', ['全部'] + [d['target'] for d in decisions], key='evidence_target')
        kind = st.selectbox('筛选证据类型', ['全部']+sorted({e['kind'] for e in evidence}), key='evidence_kind')
        by_review = {r['evidence_id']:r for r in reviews}
        rows = [e for e in evidence if (target=='全部' or e['target']==target) and (kind=='全部' or e['kind']==kind)]
        st.caption(f'当前显示 {len(rows)} 条记录。检索命中不等于已经核验的支持证据。')
        for e in rows:
            with st.container(border=True):
                st.markdown('**'+e['claim']+'**')
                st.caption(f"{e['id']} · {e['target']} · {e['kind']} · {e['source_id']}")
                st.write(f"方向：{e['direction']} ｜ 人工核验：{e['curated']} ｜ 规则审查：{'通过' if by_review[e['id']]['eligible'] else '待处理'}")
                if urlsplit(e.get('source_url','')).scheme in ('http','https'):
                    st.link_button('打开原始来源', e['source_url'])
                with st.expander('审查原因、研究详情与产物定位'):
                    st.json({'review':by_review[e['id']], 'details':e.get('details',{}), 'limitations':e.get('limitations',[]), 'artifact':e.get('artifact'), 'sha256':e.get('artifact_sha256')})
        if not rows: st.info('当前筛选下没有记录。')
    with tabs[2]:
        st.info('这里只展示数据集发现结果，尚未执行表达矩阵、供者 QC 或差异分析。')
        for step in plan:
            if step['module']=='single_cell_discovery':
                result=step.get('result',{})
                st.write(f"扫描 {result.get('collections_scanned','—')} 个 collection，匹配 {result.get('total_matches','—')} 个。")
                for c in result.get('matches',[]):
                    with st.container(border=True):
                        st.markdown('**'+c.get('name','未命名')+'**')
                        st.caption(c.get('collection_id',''))
                        st.write('疾病、细胞类型、供者和对照相关性：待人工核验')
                        if urlsplit(c.get('url','')).scheme in ('http','https'): st.link_button('查看数据集',c['url'])
    with tabs[3]:
        st.caption('展示可审计的执行事件与来源；不展示或推测模型内部思维。')
        st.dataframe([{k:s.get(k,'未记录') for k in ['id','status','started_at','finished_at']} for s in plan], width='stretch')
        for step in plan:
            with st.expander(step['id']+' · '+step['status']):
                st.json(step)
                path=root/step.get('artifact','__missing__')
                if path.is_file():
                    raw=json.loads(path.read_text())
                    st.write('查询地址：',raw.get('url','未记录'))
                    st.write('数据获取时间（可能来自缓存）：',raw.get('retrieved_at','未记录'))
                    if st.checkbox('展示原始响应',key='raw_'+root.name+'_'+step['id']): st.json(raw)
        st.warning('当前尚未记录逐次 HTTP 重试、逐条人工纳入/排除理由及模型对话审计。')
    with tabs[4]:
        from .visual_report import render
        import streamlit.components.v1 as components
        components.html(render(root),height=1000,scrolling=True)
