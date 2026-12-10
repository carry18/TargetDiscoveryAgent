"""Conversation-first target discovery workspace."""
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
import streamlit as st
from target_agent import settings
from target_agent.model_client import ModelClient
from target_agent.chat_coordinator import ChatCoordinator
from target_agent.research_agent import ResearchAgent
from target_agent.research_scope import DEPTH

ROOT=Path(__file__).resolve().parent
CHATS=ROOT/'chat_sessions'
st.set_page_config(page_title='靶点发现 · Research',page_icon='🧬',layout='centered',initial_sidebar_state='collapsed')
st.markdown('''<style>
.stApp {background:#f8faf9;color:#172d29;}
.block-container {max-width:900px;padding-top:3.2rem;padding-bottom:5rem;}
[data-testid="stHeader"] {background:rgba(248,250,249,.92);}
[data-testid="stSidebar"] {background:#eef3f0;}
[data-testid="stChatMessage"] {background:white;border:1px solid #e5ece8;border-radius:16px;padding:1.25rem;margin-bottom:1rem;}
[data-testid="stChatInput"] {border-radius:16px;}
h1,h2,h3 {letter-spacing:-.035em;color:#173e34;}
.hero {padding:2.5rem 0 2rem;}
.eyebrow {font-size:.74rem;letter-spacing:.18em;color:#547669;margin-bottom:1.2rem;}
.hero h1 {font-size:2.5rem;line-height:1.35;font-weight:600;margin:0 0 1rem;}
.hero p {color:#71847c;font-size:1rem;line-height:1.9;}
.brand {font-size:.85rem;color:#547669;letter-spacing:.05em;padding-bottom:1.5rem;}
[data-testid="stBottom"] > div {background:#f8faf9;}
</style>''',unsafe_allow_html=True)

if 'chat_settings' not in st.session_state:
    try: st.session_state.chat_settings=settings.load()
    except Exception: st.session_state.chat_settings={}
if 'conversation' not in st.session_state:
    st.session_state.conversation={'id':uuid.uuid4().hex,'title':'新对话','messages':[],'runs':[]}
if st.session_state.pop('clear_inputs',False):
    for key in ('chat_url','chat_key','chat_model','chat_timeout'): st.session_state.pop(key,None)

def save_chat():
    CHATS.mkdir(parents=True,exist_ok=True)
    c=st.session_state.conversation
    c['updated_at']=datetime.now(timezone.utc).isoformat()
    path=CHATS/(c['id']+'.json'); temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(c,ensure_ascii=False,indent=2)); temp.replace(path)

def append(role,content,**extra):
    st.session_state.conversation['messages'].append({'role':role,'content':content,**extra})
    save_chat()

with st.sidebar:
    st.markdown('### 靶点发现')
    st.page_link('pages/1_基因证据库.py',label='🧬 基因证据库')
    if st.button('＋ 新对话',use_container_width=True):
        st.session_state.conversation={'id':uuid.uuid4().hex,'title':'新对话','messages':[],'runs':[]}
        st.rerun()
    with st.expander('模型设置',expanded=not bool(st.session_state.chat_settings.get('api_key'))):
        saved=st.session_state.chat_settings
        base_url=st.text_input('API 地址',saved.get('base_url','https://api.deepseek.com'),key='chat_url')
        api_key=st.text_input('API Key',saved.get('api_key',''),type='password',key='chat_key')
        model=st.text_input('模型',saved.get('model','deepseek-chat'),key='chat_model')
        timeout=st.number_input('请求超时（秒）',5,300,int(saved.get('timeout',60)),key='chat_timeout')
        if st.button('保存模型设置'):
            try:
                settings.save(base_url,model,timeout,api_key)
                st.session_state.chat_settings={'base_url':base_url,'model':model,'timeout':timeout,'api_key':api_key}
                st.success('已保存，密钥存于系统钥匙串。')
            except Exception: st.error('保存失败，请检查配置与钥匙串权限。')
        if st.button('测试连接'):
            try: ModelClient(base_url,api_key,model,timeout).test_connection(); st.success('连接成功')
            except Exception: st.error('连接失败，请检查地址、密钥、模型和网络。')
        if st.button('清除模型设置'):
            try:
                settings.clear(); st.session_state.chat_settings={}; st.session_state.clear_inputs=True; st.rerun()
            except Exception: st.error('清除失败，请检查系统钥匙串。')
    st.caption('对话与研究记录保存在本机。')
    st.markdown('#### 最近对话')
    for path in sorted(CHATS.glob('*.json'),key=lambda p:p.stat().st_mtime,reverse=True)[:12]:
        try: prior=json.loads(path.read_text())
        except (ValueError,OSError): continue
        if st.button(prior['title'][:26],key='history_'+prior['id'],use_container_width=True):
            st.session_state.conversation=prior; st.rerun()
    with st.expander('以前的研究报告'):
        for path in sorted((ROOT/'research_runs').glob('*/report.md'),reverse=True)[:10]:
            st.download_button(path.parent.name,path.read_bytes(),file_name=path.parent.name+'.md',key='past_'+path.parent.name)

conversation=st.session_state.conversation
st.markdown('<div class="brand">🧬 &nbsp; TARGET DISCOVERY</div>',unsafe_allow_html=True)
if not conversation['messages']:
    st.markdown('''<div class="hero"><div class="eyebrow">从问题出发 · 沿证据深入</div><h1>你想研究哪一种疾病？</h1><p>告诉我疾病、研究想法，或一个尚不确定的方向。<br>我们一起明确问题，再寻找靶点、核对证据、规划验证实验。</p></div>''',unsafe_allow_html=True)
    st.caption('例如：我想研究肺腺癌中的 miRNA，看看哪些有功能证据，而不只是表达变化。')
else:
    st.caption('疾病研究 / '+conversation['title'])
for item in conversation['messages']:
    with st.chat_message(item['role'],avatar='🧬' if item['role']=='assistant' else None):
        if item.get('run_dir') and (Path(item['run_dir'])/'result.json').exists():
            from target_agent.evidence_view import load_cards, chat_summary, show_cards
            root=Path(item['run_dir'])
            result,cards=load_cards(root,ROOT/'data/evidence.sqlite3')
            manifest=json.loads((root/'manifest.json').read_text())
            st.markdown(chat_summary(result,cards,manifest['status']))
            show_cards(st,cards,conversation['id']+'-'+str(conversation['messages'].index(item)))
            with st.expander('完整报告与全部缺口'): st.markdown(item['content'])
        else:
            st.markdown(item['content'])
        if item.get('run_dir'):
            root=Path(item['run_dir'])
            with st.expander('来源与执行记录'):
                for name,label in [('report.md','研究报告'),('sources.json','原始来源'),('events.jsonl','执行日志'),('result.json','结构化结果')]:
                    if (root/name).is_file(): st.download_button(label,(root/name).read_bytes(),file_name=root.name+'-'+name,key=root.name+'-'+name)
                if (root/'manifest.json').is_file():
                    manifest=json.loads((root/'manifest.json').read_text())
                    st.caption(f"调用 {manifest['tool_calls']} 次 · 状态 {manifest['status']} · 科学审核待完成")

prompt=st.chat_input('描述你的研究问题，或继续追问…',max_chars=6000)
if prompt:
    if not api_key.strip():
        st.warning('请打开左侧栏，在“模型设置”中填写 API 地址、模型和密钥。')
        st.stop()
    if not conversation['messages']: conversation['title']=prompt[:40]
    append('user',prompt)
    with st.chat_message('user'): st.markdown(prompt)
    with st.chat_message('assistant',avatar='🧬'):
        phase='model_configuration'
        try:
            client=ModelClient(base_url,api_key,model,timeout)
            last_report=''
            if conversation['runs']:
                report=Path(conversation['runs'][-1])/'report.md'
                if report.exists(): last_report=report.read_text()
            phase='conversation_intake'
            with st.spinner('正在理解你的问题…'):
                decision=ChatCoordinator(client).respond(conversation['messages'],last_report)
            if decision['action']!='research':
                st.markdown(decision['message']); append('assistant',decision['message'])
            else:
                st.markdown(decision['message'])
                budget=DEPTH[decision['depth']]
                names={'search_literature':'检索文献','read_document':'阅读原文','search_evidence':'查阅已有证据','register_candidate':'整理候选','record_observation':'保存证据','finish':'整理结论','search_disease':'核对疾病名称','disease_targets':'调查关联靶点','resolve_rna':'核对 RNA 身份','clinical_trials':'查阅临床试验','single_cell_datasets':'寻找单细胞数据','disease_ontology_search':'查阅疾病定义','disease_ontology_term':'核对疾病范围','disease_ontology_guide':'比较相近疾病'}
                with st.status('正在沿证据调查…',expanded=False) as progress:
                    def update(event):
                        if event['kind']=='tool_start': st.write(names.get(event['tool'],'查阅资料')+'…')
                        elif event['kind']=='tool_result' and event.get('status')=='failed': st.write('这条查询暂未完成，保留缺口继续调查。')
                    scope={'intake':'conversation','depth':decision['depth'],'budget':budget,'confirmed_scope_summary':decision['research_question']}
                    phase='research_execution'
                    root,manifest=ResearchAgent(client,ROOT/'research_runs',ROOT/'data/evidence.sqlite3',max_steps=budget['max_steps'],max_calls=budget['max_calls'],max_seconds=budget['max_seconds'],on_event=update).run(decision['research_question'],scope=scope)
                    progress.update(label='已生成候选报告（待审核）' if manifest['status']=='completed' else '调查未完成：已保存候选线索与证据缺口',state='complete' if manifest['status']=='completed' else 'error')
                report=(root/'report.md').read_text()
                conversation['runs'].append(str(root))
                append('assistant',report,run_dir=str(root))
                st.rerun()
        except Exception as exc:
            import traceback
            error_id=uuid.uuid4().hex[:10]
            # No raw exception bodies, request arguments, model text or credentials.
            diagnostic={'id':error_id,'phase':phase,'type':type(exc).__name__,'at':datetime.now(timezone.utc).isoformat(),'frames':[{'file':Path(f.filename).name,'line':f.lineno,'function':f.name} for f in traceback.extract_tb(exc.__traceback__)]}
            logs=ROOT/'diagnostics'; logs.mkdir(exist_ok=True)
            (logs/(error_id+'.json')).write_text(json.dumps(diagnostic,ensure_ascii=False,indent=2))
            if isinstance(exc,TypeError):
                hint='程序接口未匹配，请重新启动应用后重试。'
            elif isinstance(exc,ValueError):
                hint='模型配置或回复格式未通过校验，尚不能继续。请重试或测试侧栏中的模型连接。'
            elif isinstance(exc,TimeoutError):
                hint='模型或数据服务响应超时，请稍后重试。'
            else:
                hint='模型或数据服务请求失败，请检查连接后重试。'
            text=f'这次请求在'+('对话理解' if phase=='conversation_intake' else '研究执行' if phase=='research_execution' else '模型配置')+f'阶段未完成。{hint} 故障编号：{error_id}。已保存的对话与研究记录仍可查阅。'
            st.error(text); append('assistant',text,error_id=error_id)
