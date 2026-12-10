"""Self-contained visual HTML and audit bundle, derived only from run artifacts."""
import html
import json
from pathlib import Path
from urllib.parse import urlsplit
import zipfile


def esc(value):
    return html.escape(str(value))


def table(headers, rows):
    return '<table><thead><tr>' + ''.join('<th>'+esc(x)+'</th>' for x in headers) + '</tr></thead><tbody>' + ''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table>'


def render(root):
    root = Path(root)
    load = lambda name: json.loads((root/name).read_text())
    q, plan, reviews, decisions = [load(n) for n in ['question.json','plan.json','review.json','decisions.json']]
    evidence = [json.loads(x) for x in (root/'evidence.jsonl').read_text().splitlines()]
    eligible = sum(r['eligible'] for r in reviews)
    by_review = {r['evidence_id']:r for r in reviews}
    body = '<header><small>TARGET DISCOVERY · RESEARCH & AUDIT</small><h1>'+esc(q['disease'])+' · '+esc(', '.join(q['candidates']))+'</h1><p>运行编号 '+esc(root.name)+'</p></header>'
    body += '<div class="cards">'+''.join(f'<div><b>{n}</b><span>{label}</span></div>' for n,label in [(len(q['candidates']),'候选靶点'),(len(evidence),'已保存线索'),(eligible,'通过规则审查'),(sum(e.get('curated',False) for e in evidence),'标记人工核验')])+'</div>'
    body += '<section class="notice"><h2>当前可作出的判断</h2><p>'+('本次尚无通过审查的证据，无法据此给出靶点有效性或优先级结论。needs_evidence 表示本次证据不足，不表示靶点无效。' if not eligible else '本次存在通过规则审查的导入证据；仍需结合研究设计和来源独立性进行科学审核。')+'</p><p>程序执行完成 ≠ 全面检索完成 ≠ 科学验证完成。</p></section>'
    body += '<h2>01 · 研究上下文</h2>'+table(['字段','设置'],[(esc(k),esc(v)) for k,v in q.items() if k not in ('evidence_files','drug_queries')])
    body += '<h2>02 · 检索与证据漏斗</h2><div class="flow">研究问题 → 基因身份 → 文献 / 临床 / 单细胞发现 → 证据审查 → 综合判断</div>'
    for step in plan:
        result=step.get('result',{})
        if step['module'] in ('literature','clinical_trial','single_cell_discovery'):
            total=result.get('total_matches',0); returned=result.get('returned',len(result.get('matches',[])))
            body += '<article><h3>'+esc(step['id'])+'</h3><p>查询匹配 '+esc(total)+' → 本次保留 '+esc(returned)+'</p><div class="bar"><i style="width:'+str(min(100,returned/max(1,int(total or 0))*100))+'%"></i></div><p class="muted">条形表示保留量占匹配量；不是证据质量或疗效评分。检索数量上限可能导致遗漏。</p></article>'
    body += '<h2>03 · 六维证据覆盖</h2>'+table(['候选','已核验维度','待补维度','状态'],[(esc(d['target']),esc(', '.join(d['covered_dimensions']) or '无'),esc(', '.join(d['missing_dimensions'])),esc(d['status'])) for d in decisions])
    body += '<h2>04 · 可追溯文献与试验线索</h2>'
    for e in evidence:
        url=e.get('source_url',''); link='<a href="'+esc(url)+'">'+esc(e['source_id'])+'</a>' if urlsplit(url).scheme in ('http','https') else esc(e['source_id'])
        body += '<article><small>'+esc(e['kind'])+' · '+esc(e['id'])+'</small><h3>'+esc(e['claim'])+'</h3><p>'+link+'</p><p>方向：'+esc(e['direction'])+'；干预：'+esc(e['intervention'])+'；人工核验：'+esc(e['curated'])+'</p><p class="muted">审查：'+esc(', '.join(by_review[e['id']]['issues']) or '通过规则审查')+'</p><details><summary>证据详情与来源定位</summary><pre>'+esc(json.dumps(e,ensure_ascii=False,indent=2))+'</pre></details></article>'
    body += '<h2>05 · 单细胞数据集候选</h2><p>仅是 collection 名称/描述发现，未分析表达矩阵。组织关键词可以命中其他疾病，需逐项审核疾病、细胞、供者与对照。</p>'
    for s in plan:
        if s['module']=='single_cell_discovery':
            body += table(['名称','collection ID','相关性'],[(esc(c.get('name','')),esc(c.get('collection_id','')),'待人工核验') for c in s.get('result',{}).get('matches',[])])
    body += '<h2>06 · 内部执行审计</h2><p>执行时间来自工作流；数据获取时间来自缓存响应，两者可能不同。以下为已有记录，不补造未保存的过程。</p>'
    audit=[]
    for s in plan:
        artifact=s.get('artifact'); raw={}
        if artifact and (root/artifact).exists():raw=load(artifact)
        audit.append((esc(s['id']),esc(s['status']),esc(s.get('started_at','未记录')),esc(s.get('finished_at','未记录')),esc(raw.get('retrieved_at','未记录')),esc(raw.get('url','本地步骤 / 未记录'))))
    body += table(['任务','状态','开始 UTC','结束 UTC','数据获取 UTC','请求 URL / 参数'],audit)
    body += '<details><summary>完整计划、参数、模块返回与错误</summary><pre>'+esc(json.dumps(plan,ensure_ascii=False,indent=2))+'</pre></details>'
    body += '<h2>07 · 审核缺口与行动</h2><ul><li>人工阅读原文，确认靶点、疾病、干预方式及研究设计；逐条记录纳入/排除理由。</li><li>临床文本命中可能只是入组标准或背景提及；需验证药物—靶点机制，再评估试验结果。</li><li>补充遗传、安全性、供者层级单细胞及扰动证据。</li><li>现有日志不包含逐次 HTTP 重试、完整软件环境锁定或独立科学审稿意见。</li><li>模型对话当前不进入运行审计；本报告不声称记录模型决策或模型内部思维过程。</li></ul>'
    css='body{font:15px/1.7 -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif;color:#223047;background:#f3f6fa;margin:0}main{max-width:1100px;margin:auto;padding:36px}header{background:#152c4a;color:white;padding:32px;border-radius:16px}h1{font-size:32px}h2{margin-top:36px}small,.muted{color:#6d829a}header small{color:#91d9dd}.cards{display:flex;gap:16px;margin:24px 0}.cards div{background:white;flex:1;padding:20px;border-radius:12px}.cards b{display:block;font-size:36px;color:#087e8b}.cards span{display:block}article,.notice{background:white;padding:20px;margin:16px 0;border-radius:12px}.notice{border-left:5px solid #df9c30}table{border-collapse:collapse;width:100%;background:white;font-size:13px;table-layout:fixed}td,th{padding:12px;text-align:left;border-bottom:1px solid #e4eaf1;overflow-wrap:anywhere}th{background:#e4edf5}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px}.bar{height:12px;background:#dfe8f2;border-radius:8px;overflow:hidden}.bar i{display:block;height:100%;min-width:3px;background:#0c8994}.flow{background:#dceff0;padding:20px;border-radius:12px}a{color:#087e8b}@media print{body{background:white}main{padding:0}article,table{break-inside:avoid}.cards div{border:1px solid #ddd}details{display:none}}'
    return '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>靶点研究与执行审计</title><style>'+css+'</style><main>'+body+'</main></html>'


def export(root, destination):
    root=Path(root); destination=Path(destination); destination.mkdir(parents=True,exist_ok=True)
    output=destination/(root.name+'-visual-report.html')
    output.write_text(render(root))
    bundle=destination/(root.name+'-audit.zip')
    with zipfile.ZipFile(bundle,'w',zipfile.ZIP_DEFLATED) as archive:
        for p in sorted(root.rglob('*')):
            if p.is_file():archive.write(p,root.name+'/'+str(p.relative_to(root)))
        archive.write(output,output.name)
    return output,bundle
