"""Read-only export and browsable review of extraction drafts; no scientific approval."""
import html,json,sqlite3,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from target_agent.fulltext_acquisition import ROOT,atomic,now
OUT=ROOT/'output/evidence_cards/full_library_v1'
def main():
 cards=[];tasks={};rejected=[]
 for p in sorted((OUT/'chunks').glob('*.json')):
  r=json.loads(p.read_text());tasks[r['job_id']]=r
  cards.extend(r['cards']);rejected.extend(dict(document_id=r['document_id'],**x) for x in r.get('rejected',[]))
 unique={c['id']:c for c in cards};cards=list(unique.values())
 checks=[]
 for c in cards:
  issues=[]
  if c['quote'] not in c['paragraph']:issues.append('quote_not_exact')
  if not (ROOT/c['source_path']).is_file():issues.append('source_missing')
  if c.get('human_approved') is not False:issues.append('unexpected_approval')
  if c.get('image_visually_inspected') is not False:issues.append('unexpected_visual_claim')
  if issues:checks.append(dict(id=c['id'],issues=issues))
 atomic(OUT/'validation_snapshot.json',dict(created_at=now(),cards=len(cards),chunks=len(tasks),issues=checks,rejected=len(rejected),scope='deterministic integrity checks, not scientific approval'))
 atomic(OUT/'rejected_snapshot.json',rejected)
 data=json.dumps(cards,ensure_ascii=False).replace('<','\\u003c')
 page='''<!doctype html><meta charset="utf-8"><title>全库证据卡草稿</title><style>body{font:16px system-ui;max-width:1100px;margin:30px auto;padding:15px;background:#f4f7fa;color:#17324d}header{position:sticky;top:0;background:#f4f7fa;padding:15px}input,button,select{padding:9px;font:inherit}article{background:white;padding:25px;border:1px solid #d9e3ec;border-radius:10px;margin:15px 0}blockquote{border-left:3px solid #1795a3;padding:12px;white-space:pre-wrap}pre{white-space:pre-wrap;overflow-wrap:anywhere}small{color:#637487}</style><header><h1>全库证据卡 · 待审核</h1><p>正文与图注抽取；图片像素未读。逐字校验不等于科学核验。</p><input id="q" placeholder="搜索靶点、疾病、主张"><button id="prev">上一页</button><button id="next">下一页</button><span id="count"></span></header><main></main><script id="data" type="application/json">DATA</script><script>
const all=JSON.parse(document.querySelector('#data').textContent);let page=0;const esc=s=>String(s??'未报告/未核验').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function render(){let q=document.querySelector('#q').value.toLowerCase(),cs=all.filter(c=>[c.target,c.disease,c.claim,c.model].join(' ').toLowerCase().includes(q));page=Math.min(page,Math.max(0,Math.ceil(cs.length/10)-1));document.querySelector('#count').textContent=` ${cs.length}张 · 第${page+1}页`;document.querySelector('main').innerHTML=cs.slice(page*10,page*10+10).map(c=>`<article><small>${esc(c.id)} · ${esc(c.document_id)}</small><h2>${esc(c.target)} — ${esc(c.disease)}</h2><p>${esc(c.claim)}</p><p>模型：${esc(c.model)}</p><p>实际干预：${esc(c.intervention)} ／ ${esc(c.target_effect)}</p><p>表型：${esc(c.phenotype)} ／ ${esc(c.phenotype_effect)}</p><p>治疗含义（待复核）：${esc(c.therapeutic_implication)}</p><p>${esc(c.therapeutic_implication_reason)}</p><blockquote>${esc(c.quote)}</blockquote><details><summary>全部字段与来源</summary><pre>${esc(JSON.stringify(c,null,2))}</pre></details></article>`).join('');}
document.querySelector('#q').oninput=()=>{page=0;render()};document.querySelector('#prev').onclick=()=>{page=Math.max(0,page-1);render()};document.querySelector('#next').onclick=()=>{page++;render()};render();</script>'''.replace('DATA',data)
 (OUT/'review.html').write_text(page)
 print(json.dumps(dict(cards=len(cards),chunks=len(tasks),issues=len(checks),rejected=len(rejected))))
if __name__=='__main__':main()
