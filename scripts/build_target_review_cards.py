"""Render the pilot in the existing EGFR figure-card style, with review export."""
import base64
import hashlib
import html
import json
import re
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/evidence_cards/target-disease-pilot'
OUT.mkdir(parents=True, exist_ok=True)
cards = json.loads((ROOT / 'output/ai_evidence_pilot/target_disease_evidence_cards.json').read_text())
old = (ROOT / 'output/evidence_cards/EGFR-Figure5-evidence-card.html').read_text()
css = re.search(r'<style>(.*?)</style>', old, re.S).group(1)
css += '''nav{max-width:1400px;margin:20px auto;display:flex;gap:12px;align-items:center;padding:0 20px}nav a{color:#087f88;background:white;padding:8px 20px;border-radius:8px}.review{margin:24px 30px;padding:24px;background:#eff7fa;border:1px solid #cddfe7;border-radius:12px}.review label{display:block;margin:14px 0 5px}textarea,select,input[type=text]{width:100%;padding:10px;border:1px solid #b9cbd6;border-radius:6px;font:inherit}textarea{min-height:85px}button{font:inherit;border:0;background:#087f88;color:white;padding:10px 20px;border-radius:8px;cursor:pointer;margin:16px 10px 0 0}blockquote{border-left:3px solid #7dbfc2;margin:12px 0;padding:6px 15px;background:#f2f7f9;overflow-wrap:anywhere}.pair{display:grid;grid-template-columns:1fr 1fr;gap:16px}.review .check{display:block}.review .check input{margin-right:8px}.notice{color:#64748b;font-size:13px}.image a{color:#087f88}@media(max-width:850px){.pair{grid-template-columns:1fr}nav{flex-wrap:wrap}.review{margin:15px;padding:16px}}'''
e = lambda value: html.escape(str(value))
nav = '<nav><strong>待审核证据卡</strong>' + ''.join(f'<a href="{e(c["target"]["label"])}.html">{e(c["target"]["label"])}</a>' for c in cards) + '</nav>'
for c in cards:
    target = c['target']['label']
    source = json.loads((ROOT / c['source']['structure_path']).read_text())
    fig = next(f for f in source['figures'] if f['id'] == c['figure']['id'])
    paragraph = source['paragraphs'][9]['text']
    image = ROOT / c['figure']['path']
    assert hashlib.sha256(image.read_bytes()).hexdigest() == c['figure']['sha256']
    assert c['source']['paragraph_quote'] in paragraph
    assert c['figure']['caption_quote'] in fig['caption']
    uri = 'data:image/jpeg;base64,' + base64.b64encode(image.read_bytes()).decode()
    full_image_uri = uri
    if target == 'MCL1':
        # Include panel label, both dose-response plots, axes and cell-line legends.
        panel_path = OUT / 'MCL1-panel-g.png'
        with Image.open(image) as original_image:
            original_image.crop((390, 630, 800, 1004)).save(panel_path)
        uri = 'data:image/png;base64,' + base64.b64encode(panel_path.read_bytes()).decode()
        c['figure']['display_crop'] = {'path':str(panel_path.relative_to(ROOT)), 'bbox_xyxy':[390,630,800,1004], 'source_sha256':c['figure']['sha256'], 'sha256':hashlib.sha256(panel_path.read_bytes()).hexdigest(), 'resampled':False}
    # Put a self-contained copy beside the HTML for reliable full-size inspection.
    (OUT / 'Figure3.jpg').write_bytes(image.read_bytes())
    extras = [('处理时间','4天（图注）'),('对照与读出','DMSO；相对存活细胞百分比'),('重复与误差','每株展示1个代表性实验，triplicate n=3；均值 ± SEM（图注）；独立生物重复待核对')] if target == 'MCL1' else [('异常背景',c['conditions']),('依赖性阈值','依赖概率 >0.5（图注）；不是药物响应阈值'),('对照与重复','本次尚未核对筛选对照、独立重复与救援实验')]
    rows = [('靶点',target),('疾病／模型',c['disease']['label']),('干预',c['intervention']),('读出／表型',c['phenotype']),('关系性质','体外药物响应' if target == 'MCL1' else '异常状态与基因依赖性的关联')] + extras
    body = f'''<header><span class="badge">AI试填 · 待你审核</span><p>靶点：<strong>{e(target)}</strong> ｜ 疾病／模型：{e(c['disease']['label'])}</p><h1>{e(c['claim'])}</h1><p><strong>适用条件：</strong>{e(c['conditions'])}</p><hr><p>A first-generation pediatric cancer dependency map</p><p>Nature Genetics · 2021 · Fig. 3 {e(c['figure']['panels'])}</p><a href="https://doi.org/{e(c['source']['doi'])}">原始文章</a></header>
<div class="grid"><section class="image"><h2>原始结果图 · 核对面板 {e(c['figure']['panels'])}</h2><a href="Figure3.jpg" target="_blank"><img src="{uri}" alt="儿童癌症依赖性原始Figure 3；本卡关注面板{e(c['figure']['panels'])}"></a><small>保留完整原图；点击查看原尺寸。a：ALK；b：BRAF；g：S63845剂量响应。</small><h2>正文关键依据</h2><blockquote>{e(c['source']['paragraph_quote'])}</blockquote><small>正文段落 p9（结构文件零起始索引）；本卡面板 {e(c['figure']['panels'])}。</small></section>
<section><h2>实验字段</h2><dl>{''.join('<dt>'+e(k)+'</dt><dd>'+e(v)+'</dd>' for k,v in rows)}</dl><h2>AI提取的观察</h2><p class="summary">{e(c['figure']['visual_observation'])}</p><h2>解释与限制</h2><div class="limits"><ul>{''.join('<li>'+e(x)+'</li>' for x in c['limitations'])}</ul><p>本卡仅覆盖选定正文及主图，尚未全面核对补充实验；未提取原始数值或重新拟合曲线。</p></div></section></div>
<details><summary>展开完整图注与正文，对照原始依据</summary><h3>原始图注</h3><p>{e(fig['caption'])}</p><h3>完整正文 p9</h3><p>{e(paragraph)}</p><p class="notice">正文定位：{e(c['source']['structure_path'])} → paragraphs[9]。图片 SHA256：{e(c['figure']['sha256'])}</p></details>
<section class="review"><h2>你的核对 · {e(c['id'])}</h2><p>请判断这张卡是否忠实于原始证据。接受卡片不等于确认靶点有效。</p>
{''.join('<label class="check"><input type="checkbox" data-check="'+str(i)+'">'+e(x)+'</label>' for i,x in enumerate(c['review']['checks']))}
<div class="pair"><div><label for="decision">审核结果</label><select id="decision"><option value="unreviewed">尚未审核</option><option value="correct">卡片正确</option><option value="needs_revision">需要修改</option><option value="insufficient_evidence">证据不足以支持卡片</option></select></div><div><label for="reviewer">审核人（可选）</label><input type="text" id="reviewer"></div></div>
<label for="revisedClaim">主张修订（可选，原AI主张保留）</label><textarea id="revisedClaim" placeholder="如果判断不准确，在这里填写修订后的证据主张"></textarea>
<label for="corrections">字段修改／审核理由</label><textarea id="corrections" placeholder="例如：疾病范围过宽、把关联写成因果、重复数解释错误……"></textarea>
<button id="save">保存本机草稿</button><button id="export">导出本卡审核JSON</button><p id="message" role="status" aria-live="polite"></p><p class="notice">草稿仅保存在当前浏览器；不会自动写入正式证据库。请导出JSON留存审核结果。</p></section>
<details><summary>展开AI原始证据卡字段</summary><pre>{e(json.dumps(c,ensure_ascii=False,indent=2))}</pre></details><footer>{e(c['id'])} ｜ AI提取与视觉核对，未人工审核。疾病本体ID尚未映射。</footer>'''
    if target == 'MCL1':
        body = body.replace('保留完整原图；点击查看原尺寸。a：ALK；b：BRAF；g：S63845剂量响应。', '主展示区为面板 g 裁图，包含上下两组曲线、坐标轴及细胞系图例；点击可查看完整 Fig. 3。')
        body = body.replace('<h2>正文关键依据</h2>', '<details style="margin:18px 0"><summary>展开完整 Fig. 3，核对面板上下文</summary><img alt="完整 Fig. 3" src="'+full_image_uri+'"></details><h2>正文关键依据</h2>')
    data = json.dumps(c, ensure_ascii=False).replace('<', '\\u003c')
    script = '''const original=JSON.parse(document.getElementById('card-data').textContent);const key='target-card-review:'+original.id;
const ids=['decision','reviewer','revisedClaim','corrections'];
function read(){return {decision:document.getElementById('decision').value,reviewer:document.getElementById('reviewer').value,revisedClaim:document.getElementById('revisedClaim').value,corrections:document.getElementById('corrections').value,checks:Array.from(document.querySelectorAll('[data-check]')).map(x=>x.checked),updated_at:new Date().toISOString()};}
try{const saved=JSON.parse(localStorage.getItem(key));if(saved){ids.forEach(id=>{document.getElementById(id).value=saved[id]||'';});document.querySelectorAll('[data-check]').forEach((x,i)=>x.checked=!!saved.checks?.[i]);document.getElementById('message').textContent='已恢复本机审核草稿。';}}catch{}
document.getElementById('save').onclick=()=>{try{localStorage.setItem(key,JSON.stringify(read()));document.getElementById('message').textContent='本机草稿已保存；正式库未更新。';}catch{document.getElementById('message').textContent='浏览器无法保存草稿，请导出JSON。';}};
document.getElementById('export').onclick=()=>{const review=read();const output={...original,human_review:review};const blob=new Blob([JSON.stringify(output,null,2)],{type:'application/json'});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=original.id+'-review.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);document.getElementById('message').textContent='已导出审核JSON，原AI字段完整保留。';};'''
    doc = '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+e(target)+'｜证据卡审核</title><style>'+css+'</style></head><body>'+nav+'<main>'+body+'</main><script type="application/json" id="card-data">'+data+'</script><script>'+script+'</script></body></html>'
    (OUT / (target+'.html')).write_text(doc)
    (OUT / (target+'.json')).write_text(json.dumps(c,ensure_ascii=False,indent=2))
(OUT / 'index.html').write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>靶点证据卡审核</title><style>'+css+'</style>'+nav+'<main><header><h1>选择一张证据卡开始核对</h1><p>MCL1 / ALK / BRAF · 原图、实验字段、解释与审核表</p></header><section class="review"><p>每卡包含明确靶点与疾病模型，核对后可导出审核JSON。</p><a href="MCL1.html">打开第一张：MCL1 →</a></section></main></html>')
print(OUT / 'index.html')
