"""Read-only views of article acquisition progress and licensed source assets."""
import hashlib,json,sqlite3
from pathlib import Path
STATUS={'fulltext_assets_obtained':'正文及页面列出的资源已获取，完整性待核查','retryable_failure':'连接或接口失败，可重试','restricted_xml':'XML下载受限，待其他合法版本','challenge_page':'网页验证拦截，待浏览器处理','fulltext_unavailable':'当前入口未取得可验证正文','pending':'等待处理','fulltext_unavailable_or_network_failure':'公开全文不可用或连接失败，待补检','fulltext_obtained_assets_pending':'正文已获取，图片/补充材料待补齐','fulltext_and_asset_package_obtained':'正文和资源包已获取，完整性待核查','institutional_or_publisher_oa_pending':'待出版商开放或机构路径','identity_mismatch':'文献身份不一致，已暂停','retracted_excluded':'撤稿相关，已排除'}
def acquisition(root,document_id):
 path=Path(root)/'data/fulltext/acquisition.sqlite3'
 if not path.exists():return None
 c=sqlite3.connect('file:'+str(path)+'?mode=ro',uri=True);c.row_factory=sqlite3.Row
 row=c.execute('SELECT * FROM articles WHERE id=?',(document_id,)).fetchone();c.close()
 return dict(row) if row else None
def source_figures(root,document_id):
 row=acquisition(root,document_id)
 if not row:return []
 payload=json.loads(row['payload']);rel=payload.get('structure_path')
 if not rel:return []
 p=(Path(root)/rel).resolve()
 if not p.is_relative_to(Path(root).resolve()) or not p.exists():return []
 try:return json.loads(p.read_text()).get('figures',[])
 except (ValueError,OSError):return []
def show_source_assets(st,root,document_id,key):
 row=acquisition(root,document_id)
 if not row:return
 r=json.loads(row['payload']);st.caption('全文采集：'+STATUS.get(row['status'],row['status']))
 if r.get('candidate_pdf_retained_at'):st.caption('已保存待核验PDF候选，尚未通过文献身份校验。')
 if r.get('identity_review'):st.caption('文献标识存在差异；原文和核查记录已保留，待人工确认。')
 assets=r.get('assets',[])
 if r.get('source'):st.caption('正文来源：'+r['source'])
 if r.get('attempts'):
  with st.expander('全文获取记录'):st.json(r['attempts'],expanded=False)
 if r.get('asset_attempts'):
  with st.expander('图片与补充材料获取记录'):st.json(r['asset_attempts'],expanded=False)
 if r.get('discovered_urls'):
  with st.expander('其他全文地址（访问及内容待核验）'):st.json(r['discovered_urls'],expanded=False)
 if not assets:return
 with st.expander('本文全文、图片与补充材料文件'):
  options={str(i):a for i,a in enumerate(assets)}
  selected=st.selectbox('选择文件',list(options),format_func=lambda i:Path(options[i]['path']).name+' · '+options[i]['kind'],key='asset-select-'+key)
  a=options[selected];p=(Path(root)/a['path']).resolve()
  if p.is_relative_to(Path(root).resolve()) and p.exists():
   st.caption('文件已保留来源与SHA256校验记录。')
   if st.button('准备下载所选文件',key='asset-ready-'+key):
    if hashlib.sha256(p.read_bytes()).hexdigest()!=a['sha256']:st.error('文件校验不通过。')
    else:st.download_button('下载 '+p.name,p.read_bytes(),file_name=p.name,key='asset-download-'+key)
  if r.get('license_text'):st.write('原文许可：'+r['license_text'])
def show_progress(st,root):
 path=Path(root)/'data/fulltext/acquisition.sqlite3'
 if not path.exists():st.info('采集队列未建立。');return
 c=sqlite3.connect('file:'+str(path)+'?mode=ro',uri=True);c.row_factory=sqlite3.Row
 counts={r[0]:r[1] for r in c.execute('SELECT status,count(*) FROM articles GROUP BY status')};total=sum(counts.values());success=sum(counts.get(k,0) for k in ['fulltext_obtained_assets_pending','fulltext_and_asset_package_obtained','fulltext_assets_obtained'])
 for filename,label in [('worker.json','主采集'),('recovery_worker.json','开放版本补缺'),('assets_worker.json','图片与补充材料'),('browser_worker.json','浏览器补齐')]:
  state_path=Path(root)/'data/fulltext'/filename
  if state_path.exists():
   info=json.loads(state_path.read_text());state=info.get('state','unknown');st.caption(label+'：'+{'running':'进行中','finished':'本轮完成','finished_with_errors':'本轮结束，有错误待核查','finished_after_recovery':'本轮完成，运行错误已恢复','awaiting_remote_debugging_approval':'待确认浏览器连接','waiting_for_primary':'等待主采集完成'}.get(state,state))
 st.subheader('正文、图片与补充材料采集');a,b,d=st.columns(3);a.metric('逐篇队列',total);b.metric('正文已获取',success);d.metric('等待处理',counts.get('pending',0))
 choice_path=Path(root)/'data/fulltext/batch_choice.json'
 choice=json.loads(choice_path.read_text()) if choice_path.exists() else {}
 st.caption(('已选择包含补充材料。' if choice.get('include_si') else '当前未请求补充材料。')+'资源包已获取不表示补充材料完整性已经审核；失败文章仍保留待办。刷新页面查看当前进度。')
 if st.button('刷新采集进度'):st.rerun()
 st.table([dict(状态=STATUS.get(k,k),文章数=v) for k,v in counts.items()])
 q=st.text_input('搜索采集队列标题');status=st.selectbox('采集状态',['all']+list(counts),format_func=lambda s:'全部' if s=='all' else STATUS.get(s,s))
 rows=c.execute('SELECT * FROM articles WHERE instr(lower(title),lower(?))>0 AND (?=\'all\' OR status=?) ORDER BY CASE WHEN status=\'pending\' THEN 1 ELSE 0 END,id',(q,status,status)).fetchall();page=st.number_input('采集队列页码',1,max(1,(len(rows)+19)//20),1)
 for row in rows[(page-1)*20:page*20]:
  with st.expander(row['title']+' · '+STATUS.get(row['status'],row['status'])):
   show_source_assets(st,root,row['id'],row['id']);st.json(json.loads(row['payload']),expanded=False)
 c.close()
