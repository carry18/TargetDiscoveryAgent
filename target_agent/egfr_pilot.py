"""Internal article-to-paragraph-to-observation test UI."""
import json
from pathlib import Path
import streamlit as st


def show():
    path=Path(__file__).resolve().parents[1]/'docs/egfr_pilot/evidence_cards.json'
    if not path.exists():
        st.info('尚无内部试填数据。');return
    data=json.loads(path.read_text())
    st.subheader('EGFR · 原文证据提取内部测试')
    st.warning('历史原始研究的展示与字段试填测试；未人工批准，不是系统综述或当前治疗建议。')
    st.caption('两篇全文、三条观察。未读取你的 API Key，未调用配置模型；本轮为源码可追溯的手动试填。')
    for r in data['records']:
        with st.container(border=True):
            st.markdown('### '+r['title'])
            st.caption(f"{r['pmcid']} · PMID {r.get('pmid')} · DOI {r.get('doi')}")
            st.link_button('打开文章全文',r['source_url'])
            left,right=st.columns(2)
            with left:
                st.markdown('**原文依据段落**')
                st.caption(f"{r['locator']['section']} · body 段落 {r['locator']['paragraph_index']}（从 0 开始）")
                st.write(r['source_paragraph'])
            with right:
                st.markdown('**'+r['evidence_label']+'**')
                st.write(r['extracted_evidence'])
                st.write('研究背景：'+r['observed_context'])
                st.write('药物：'+r['drug'])
                st.warning('；'.join(r['limitations']))
                st.caption('提取：draft ｜ 人工审核：pending')
            with st.expander('待补字段与原始定位'):
                st.json({k:r[k] for k in ['id','source_artifact','source_sha256','locator','missing_fields','extraction_method']})
    with st.expander('本轮获取失败记录'):
        st.json(data['failures'])
    st.download_button('下载本轮证据试填 JSON',path.read_bytes(),file_name='egfr-evidence-pilot.json',mime='application/json')
