"""Standalone evidence cards and local human-review drafts; no database writes."""
import hashlib
import html
import json
import re
import shutil
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'output/ai_evidence_pilot/batch35'
OUT=ROOT/'output/evidence_cards/target-disease-pilot/batch-35'
OUT.mkdir(parents=True,exist_ok=True)
(OUT/'assets').mkdir(exist_ok=True)


def main():
    cards=[]
    existing=json.loads((ROOT/'output/ai_evidence_pilot/target_disease_evidence_cards.json').read_text())
    for c in existing:
        structure=json.loads((ROOT/c['source']['structure_path']).read_text())
        fig=next(f for f in structure['figures'] if f['id']==c['figure']['id'])
        target=c['target']['label']
        cards.append(dict(target=target,target_type='gene/protein',disease=c['disease']['label'],model=c['disease']['label'],claim=c['claim'],intent=c['intent'],intervention=c['intervention'],phenotype=c['phenotype'],direction='inhibit',relation='supports',controls='DMSO' if target=='MCL1' else '未核验',replication='每株展示1个代表性实验，triplicate n=3；均值±SEM；独立生物重复待核对' if target=='MCL1' else '未核验',conditions=c['conditions'],limitations=c['limitations'],paragraph_id='p9',quote=c['source']['paragraph_quote'],figure_id=c['figure']['id'],panels=c['figure']['panels'],caption_quote=c['figure']['caption_quote'],human_check=c['review']['checks'],document_id=c['source']['document_id'],title='A first-generation pediatric cancer dependency map',doi=c['source']['doi'],source_path=c['source']['structure_path'],source_sha256=hashlib.sha256((ROOT/c['source']['structure_path']).read_bytes()).hexdigest(),paragraph=structure['paragraphs'][9]['text'],caption=fig['caption'],figure_label=fig['label'],image_path=c['figure']['path'],image_sha256=c['figure']['sha256'],ai_model='当前会话（已做视觉核对）',ai_input='正文、图注与图片；人工审核仍待完成',image_visually_inspected=True,quote_verified=True,caption_quote_verified=True,review_status='unreviewed',human_approved=False))
    for r in json.loads((SOURCE/'extraction_results.json').read_text()):
        cards.extend(r['cards'])
    assert 30<=len(cards)<=40, f'Expected 30–40 actual verified-source cards, got {len(cards)}'
    for i,c in enumerate(cards):
        c['id']=f'REVIEW-{i+1:03d}'
        image=ROOT/c['image_path']
        assert hashlib.sha256(image.read_bytes()).hexdigest()==c['image_sha256']
        assert c['quote'] in c['paragraph'] and c['caption_quote'] in c['caption']
        name=c['image_sha256'][:20]+image.suffix
        shutil.copyfile(image,OUT/'assets'/name)
        c['image_url']='assets/'+name
        c['display_url']=c['image_url']
        if i==0:
            crop=ROOT/'output/evidence_cards/target-disease-pilot/MCL1-panel-g.png'
            shutil.copyfile(crop,OUT/'assets/MCL1-panel-g.png')
            c['display_url']='assets/MCL1-panel-g.png'
        c['paper_group']=c['document_id']
    (OUT/'cards.json').write_text(json.dumps(cards,ensure_ascii=False,indent=2))
    report=dict(cards=len(cards),papers=len({c['document_id'] for c in cards}),targets=sorted({c['target'] for c in cards}),exact_paragraph_quotes=sum(c['quote_verified'] for c in cards),exact_caption_quotes=sum(c['caption_quote_verified'] for c in cards),images=len({c['image_sha256'] for c in cards}),human_approved=0,scope='selected excerpts and figures; not an exhaustive literature review',review_storage='browser local drafts and user-exported JSON; formal evidence database unchanged')
    (OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    old=(ROOT/'output/evidence_cards/EGFR-Figure5-evidence-card.html').read_text()
    css=re.search(r'<style>(.*?)</style>',old,re.S).group(1)
    css+='''body{padding-bottom:40px}.toolbar{position:sticky;top:0;z-index:5;background:#f5f8fcf5;border-bottom:1px solid #d6e0e9;padding:12px 24px;backdrop-filter:blur(12px)}.toolbar>div{max-width:1340px;margin:auto;display:flex;gap:10px;align-items:center;flex-wrap:wrap}.toolbar button{margin:0}button,select,input,textarea{font:inherit}button{border:0;border-radius:7px;padding:8px 16px;background:#087f88;color:white;cursor:pointer}button:disabled{background:#b2bfc8;cursor:default}select,input[type=search]{border:1px solid #b8c8d4;padding:8px;border-radius:7px;max-width:100%}#jump{max-width:430px}.muted{color:#657890;font-size:13px}.chips{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}.chip{background:#ffffff17;border:1px solid #ffffff35;border-radius:7px;padding:4px 10px}.review{margin:24px 30px;padding:22px;background:#eff7fa;border:1px solid #ccdfe8;border-radius:12px}.review label{display:block;margin:12px 0 5px}.review textarea,.review input[type=text],.review select{width:100%;padding:9px;border:1px solid #b8cbd6;border-radius:6px;max-width:none}.review textarea{min-height:85px}.pair{display:grid;grid-template-columns:1fr 1fr;gap:14px}.review .check{margin:9px 0}.review .check input{margin-right:8px}.review button{margin:15px 10px 0 0}blockquote{margin:10px 0;background:#f3f7fa;padding:12px 15px;border-left:3px solid #76b9be;overflow-wrap:anywhere}.image a{color:#087f88}.image-note{padding:10px;background:#fff8eb;border-radius:7px}.grid{align-items:start}header h1{font-size:23px}.source-text{line-height:1.9;overflow-wrap:anywhere}mark{background:#fff0b4}main{margin-top:20px}.empty{padding:40px}#notice{max-width:1340px;margin:12px auto;padding:0 24px}.review details{margin:12px 0}.alert{background:#fff0cc;color:#77510a;padding:10px;border-radius:7px}a{overflow-wrap:anywhere}@media(max-width:850px){.toolbar{padding:10px}.grid{padding:20px}.pair{grid-template-columns:1fr}.review{margin:15px;padding:16px}header{padding:22px}#jump{max-width:100%;width:100%}header h1{font-size:20px}}'''
    content='''<div class="toolbar"><div><strong>靶点—疾病证据卡</strong><span id="progress" aria-live="polite"></span><button id="prev">← 上一张</button><select id="jump" aria-label="选择证据卡"></select><button id="next">下一张 →</button><input id="search" type="search" placeholder="查靶点、疾病或模型" aria-label="搜索证据卡"><select id="filter" aria-label="筛选审核状态"><option value="all">全部卡片</option><option value="pending">待审核</option><option value="correct">卡片正确</option><option value="needs_revision">需修改</option><option value="insufficient_evidence">证据不足</option></select><button id="exportAll">导出全部审核</button></div></div><p id="notice" class="muted">每卡一个具体主张；同篇多卡不等于多项独立研究。新卡由AI读取正文与图注提取，原图供你核对；不代表AI已逐图完成视觉验证。输入自动保存在当前浏览器，请导出JSON留存。</p><main id="card"></main>'''
    script=r'''
const cards=JSON.parse(document.getElementById('data').textContent), storageKey='target-evidence-review-batch35-v1';
const byId=Object.fromEntries(cards.map(c=>[c.id,c]));let reviews={},current=cards[0].id,storageOK=true;
try{reviews=JSON.parse(localStorage.getItem(storageKey)||'{}');}catch{storageOK=false;}
const esc=v=>String(v??'未核验').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
const $=id=>document.getElementById(id);
function reviewed(id){return reviews[id]?.decision&&reviews[id].decision!=='pending';}
function available(){const q=$('search').value.trim().toLowerCase(),state=$('filter').value;return cards.filter(c=>(!q||[c.target,c.disease,c.model,c.claim].join(' ').toLowerCase().includes(q))&&(state==='all'||(state==='pending'?!reviewed(c.id):reviews[c.id]?.decision===state)));}
function refreshNav(){const list=available();$('jump').innerHTML=list.map(c=>`<option value="${c.id}">${c.id.slice(-3)} · ${esc(c.target)} · ${esc(c.disease)}</option>`).join('');if(list.some(c=>c.id===current))$('jump').value=current;const pos=list.findIndex(c=>c.id===current);$('prev').disabled=pos<=0;$('next').disabled=pos<0||pos>=list.length-1;$('progress').textContent=`已审核 ${cards.filter(c=>reviewed(c.id)).length}/${cards.length} · 当前 ${cards.findIndex(c=>c.id===current)+1}/${cards.length}`;}
function save(){const c=byId[current];if(!$('decision'))return;reviews[c.id]={decision:$('decision').value,reviewer:$('reviewer').value,edits:Object.fromEntries(['target','disease','model','claim','intervention','phenotype','panels'].map(k=>[k,$('edit-'+k).value])),notes:$('notes').value,checks:Array.from(document.querySelectorAll('[data-check]')).map(x=>x.checked),updated_at:new Date().toISOString()};try{localStorage.setItem(storageKey,JSON.stringify(reviews));storageOK=true;}catch{storageOK=false;}$('saveStatus').textContent=storageOK?'审核草稿已自动保存在本机；正式证据库未更新。':'浏览器无法保存草稿；请立即导出JSON留存。';$('progress').textContent=`已审核 ${cards.filter(c=>reviewed(c.id)).length}/${cards.length} · 当前 ${cards.findIndex(c=>c.id===current)+1}/${cards.length}`;}
function quoted(full,quote){const i=full.indexOf(quote);return i<0?esc(full):esc(full.slice(0,i))+'<mark>'+esc(quote)+'</mark>'+esc(full.slice(i+quote.length));}
const fieldLabels={target:'靶点',disease:'疾病',model:'模型',claim:'证据主张',intervention:'干预',phenotype:'表型',panels:'图像面板'};
function render(id){current=id;const c=byId[id],r=reviews[id]||{};refreshNav();const checks=['靶点、疾病与模型提取正确','干预、表型、对照与重复提取正确','原文、图注和对应图片支持该卡主张','解释未夸大关联、因果或临床疗效'];
let rows=[['靶点与类型',c.target+' · '+c.target_type],['疾病',c.disease],['实验模型',c.model],['干预',c.intervention],['表型',c.phenotype],['本实验干预方向',{inhibit:'抑制／功能缺失',activate:'激活／过表达',replace:'补回／恢复',unknown:'未知'}[c.direction]||c.direction],['对照',c.controls],['重复与误差',c.replication],['适用条件',c.conditions]];
$('card').innerHTML=`<header><span class="badge">AI提取 · ${esc(c.id)} · 待人工核对</span><div class="chips"><span class="chip">靶点：${esc(c.target)}</span><span class="chip">疾病：${esc(c.disease)}</span></div><h1>${esc(c.claim)}</h1><p>模型：${esc(c.model)}</p><p>本实验方向不能直接视为治疗建议。</p><hr><p>${esc(c.title)}</p><p>${esc(c.figure_label)} · 面板 ${esc(c.panels)} · <a href="https://doi.org/${encodeURI(c.doi)}" target="_blank" rel="noreferrer">原始论文</a></p></header>
<div class="grid"><section class="image"><h2>${c.display_url!==c.image_url?'对应面板裁图':'对应原始图（完整显示）'}</h2><p class="image-note">本卡定位：${esc(c.figure_label)}，面板 ${esc(c.panels)}。${c.display_url!==c.image_url?'已裁出g面板，包含两组曲线及图例。':'当前为整张原图，请按面板字母核对；未做未经确认的自动裁图。'} <a href="${c.image_url}" target="_blank">打开原尺寸图 ↗</a></p><a href="${c.image_url}" target="_blank"><img src="${c.display_url}" alt="${esc(c.target)}证据来源：${esc(c.figure_label)}；面板${esc(c.panels)}"></a><small>${c.image_visually_inspected?'当前会话已查看图片，仍待你科学审核。':'AI输入为正文和图注；该图片尚待人工视觉核对。'}</small><h2>正文关键依据</h2><blockquote>${esc(c.quote)}</blockquote><small>正文 ${esc(c.paragraph_id)}（结构文件零起始索引）；逐字匹配已通过。</small><h2>图注关键依据</h2><blockquote>${esc(c.caption_quote)}</blockquote></section>
<section><h2>实验字段</h2><dl>${rows.map(([k,v])=>'<dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd>').join('')}</dl><h2>AI提取的证据判断</h2><p class="summary">${esc(c.claim)}</p><p class="muted">表达意图：${esc({experimental_finding:'实验发现',association_finding:'关联发现',mechanistic_interpretation:'机制解释'}[c.intent]||c.intent)}；来源：${esc(c.ai_model)}。</p><h2>解释与限制</h2><div class="limits"><ul>${c.limitations.map(x=>'<li>'+esc(x)+'</li>').join('')}</ul></div><h2>建议核对的问题</h2><ul>${c.human_check.map(x=>'<li>'+esc(x)+'</li>').join('')}</ul></section></div>
<details><summary>展开完整正文与图注（高亮引用），对照上下文</summary><h3>正文 ${esc(c.paragraph_id)}</h3><p class="source-text">${quoted(c.paragraph,c.quote)}</p><h3>图注</h3><p class="source-text">${quoted(c.caption,c.caption_quote)}</p><p class="muted">DOI：${esc(c.doi)}<br>结构文件：${esc(c.source_path)}<br>图片SHA256：${esc(c.image_sha256)}</p></details>
<section class="review"><h2>你的审核 · ${esc(c.id)} · ${esc(c.target)}</h2><p>判断这张证据卡是否做对，不要求在这里决定靶点是否值得开发。</p>${checks.map((x,i)=>`<label class="check"><input type="checkbox" data-check="${i}">${esc(x)}</label>`).join('')}
<div class="pair"><div><label for="decision">审核结果</label><select id="decision"><option value="pending">尚未审核</option><option value="correct">卡片正确</option><option value="needs_revision">需要修改</option><option value="insufficient_evidence">证据不足以支持卡片</option></select></div><div><label for="reviewer">审核人（可选）</label><input id="reviewer" type="text"></div></div><details><summary>修改具体字段（原AI版本保留）</summary><div class="pair">${Object.entries(fieldLabels).map(([k,label])=>`<div><label for="edit-${k}">${esc(label)}</label>${k==='claim'?`<textarea id="edit-${k}"></textarea>`:`<input id="edit-${k}" type="text">`}</div>`).join('')}</div></details><label for="notes">审核理由／其他修改意见</label><textarea id="notes" placeholder="记录哪里不正确，以及你建议如何修改"></textarea><button id="saveDraft">保存本卡草稿</button><button id="exportOne">导出本卡审核</button><p id="saveStatus" class="muted">${storageOK?'填写后自动保存在当前浏览器；请导出JSON留存。':'浏览器无法保存草稿，请导出JSON留存。'}</p></section><footer>${esc(c.id)} ｜ 同篇多卡不等于独立重复证据。正文与图注逐字匹配只验证来源存在，不能替代你的审核。</footer>`;
$('decision').value=r.decision||'pending';$('reviewer').value=r.reviewer||'';$('notes').value=r.notes||'';Object.keys(fieldLabels).forEach(k=>$('edit-'+k).value=r.edits?.[k]??c[k]);document.querySelectorAll('[data-check]').forEach((el,i)=>el.checked=!!r.checks?.[i]);document.querySelector('.review').addEventListener('input',save);document.querySelector('.review').addEventListener('change',save);$('saveDraft').onclick=save;$('exportOne').onclick=()=>{save();download([byId[current]],current+'-review.json');};}
function download(selected,name){const payload={schema_version:'human-review-export-1',exported_at:new Date().toISOString(),scope:'human review of evidence extraction, not a target efficacy approval',cards:selected.map(c=>({ai_original:c,human_review:reviews[c.id]||{decision:'pending'}}))};const url=URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
function move(delta){save();const list=available();const pos=list.findIndex(c=>c.id===current);if(list[pos+delta]){render(list[pos+delta].id);window.scrollTo(0,0);}}
$('prev').onclick=()=>move(-1);$('next').onclick=()=>move(1);$('jump').onchange=()=>{const id=$('jump').value;save();render(id);window.scrollTo(0,0);};
function filter(){save();const list=available();if(list.length){render(list.some(c=>c.id===current)?current:list[0].id);}else{$('card').innerHTML='<div class="empty">没有匹配卡片；请调整搜索或审核状态筛选。</div>';refreshNav();}}
$('filter').onchange=filter;$('search').oninput=filter;$('exportAll').onclick=()=>{save();download(cards,'evidence-cards-'+cards.length+'-review.json');};render(current);
'''
    data=json.dumps(cards,ensure_ascii=False).replace('<','\\u003c')
    page='<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+str(len(cards))+'张靶点证据卡 · 人工审核</title><style>'+css+'</style></head><body>'+content+'<script type="application/json" id="data">'+data+'</script><script>'+script+'</script></body></html>'
    (OUT/'index.html').write_text(page)
    (OUT/'review-app.js').write_text(script)
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':main()
