"""Source-backed partial output and shared report rendering."""
import re

def partial_result(tools,reason):
    findings=[]
    for cid in sorted(tools.candidates):
        row=tools.db.conn.execute('SELECT payload FROM entities WHERE id=?',(cid,)).fetchone()
        if not row: continue
        import json
        entity=json.loads(row[0]); ids=set(entity.get('identifiers',[])); matches=[]; scores=[]
        for sid,source in tools.sources.items():
            disease=source.get('data',{}).get('disease') or {}
            for item in disease.get('associatedTargets',{}).get('rows',[]):
                target=item.get('target',{})
                if target.get('id') in ids:
                    matches.append(sid); scores.append(str(item.get('score')))
        observations=[]
        for oid in sorted(tools.observations):
            o=tools.db.conn.execute('SELECT document FROM observations WHERE id=? AND subject=?',(oid,cid)).fetchone()
            if o and o['document'] in tools.documents: matches.append(o['document']); observations.append(oid)
        if not matches: continue
        conclusion='已有来源支持将其纳入待核验调查候选；尚未完成机制、干预方向与安全性评价。'
        if scores: conclusion+=' Open Targets 疾病关联分数：'+', '.join(scores)+'；该分数不是疗效概率或可干预性评分。'
        findings.append({'candidate_id':cid,'candidate_label':entity['label'],'role':'unclassified','conclusion':conclusion,'source_ids':sorted(set(matches)),'observation_ids':observations,'direction':'unknown','limitations':'系统根据已保存来源整理的初步候选，不是治疗推荐；未完整科学审核。','next_experiment':'先核验具体分子状态及疾病背景，再设计方向性扰动与救援实验。'})
    return {'summary':'本次调查未完整完成，以下保留已有来源支持的初步调查候选；不代表已验证的治疗靶点。','findings':findings,'gaps':[reason,'未完成全部证据轴和RNA候选调查；未列出不表示没有相关靶点。'],'completion':'partial','generated_by':'deterministic_source_recovery'}

def render(question,manifest,result,documents):
    lines=['# 靶点研究报告',f"\n执行状态：{manifest['status']}；科学审核：待人工审核。",'\n'+result['summary']]
    labels={'driver_dependency':'驱动依赖','susceptibility_mechanism':'易感机制','synthetic_lethal_partner':'合成致死伙伴','delivery_antigen':'递送抗原','regulatory_rna':'调控RNA','unclassified':'待核验候选'}
    findings=result.get('findings',[])
    if findings:
        lines+=['\n## 候选调查清单','\n以下是研究优先调查线索，不是临床用药建议。','\n|候选|类型|干预方向|来源|','|---|---|---|---|']
        for f in findings:
            label=f.get('candidate_label',f['candidate_id']).replace('|','/')
            lines.append(f"|{label}|{labels.get(f['role'],f['role'])}|{f['direction']}|{', '.join(f['source_ids'])}|")
        for f in findings:
            lines += [f"\n### {f.get('candidate_label',f['candidate_id'])}",f['conclusion'],'\n限制：'+f['limitations'],'\n下一步：'+f['next_experiment'],'\n来源：'+', '.join(f['source_ids']),'\n观察：'+(', '.join(f['observation_ids']) or '尚未形成已定位实验观察')]
    else: lines+=['\n尚无足够可追溯的候选记录；不代表不存在有效靶点。']
    lines+=['\n## 证据缺口',*['- '+g for g in result.get('gaps',[])],'\n## 已获取文献（不代表全部与疾病相关）']
    for did,d in documents.items():
        ids=d.get('identifiers',{})
        url=('https://pubmed.ncbi.nlm.nih.gov/'+str(ids['pmid'])+'/') if ids.get('pmid') else ('https://doi.org/'+ids['doi'] if ids.get('doi') else '')
        label=d.get('title',did)
        lines.append(f'- {did} · '+(f'[{label}]({url})' if url else label))
    lines+=['\n## 研究范围',question]
    return '\n'.join(lines)

def recover_run(run_dir,db_path='data/evidence.sqlite3'):
    """Write a separate recovery revision; never overwrite original run artifacts."""
    import json
    import uuid
    from pathlib import Path
    from .evidence_db import EvidenceDB, dump, now
    from .research_agent import ResearchTools
    original=Path(run_dir)
    manifest=json.loads((original/'manifest.json').read_text())
    sources=json.loads((original/'sources.json').read_text())
    revision=original.parent/(original.name+'-recovered-'+uuid.uuid4().hex[:6]); revision.mkdir()
    db=EvidenceDB(db_path)
    try:
        tools=ResearchTools(db,revision,manifest.get('scope'))
        tools.documents=sources['documents']; tools.sources=sources['other_sources']
        for line in (original/'events.jsonl').read_text().splitlines():
            e=json.loads(line)
            if e.get('kind')=='tool_result' and e.get('status')=='completed':
                if e['tool']=='register_candidate': tools.candidates.add(e['result']['id'])
                elif e['tool']=='record_observation': tools.observations.add(e['result']['id'])
        repairs=[]
        # Replay explicit candidate declarations from saved model tool requests.
        # Only irrelevant RNA-only fields are removed; no entity IDs are guessed.
        messages_path=original/'messages.json'
        submissions=[]
        if messages_path.exists():
            for message in json.loads(messages_path.read_text()):
                for call in message.get('tool_calls',[]):
                    name=call.get('function',{}).get('name')
                    try: args=json.loads(call['function']['arguments'])
                    except (KeyError,ValueError): continue
                    if name=='register_candidate' and args.get('id') not in tools.candidates:
                        if args.get('kind')!='mirna': args={k:v for k,v in args.items() if k not in ('maturation','arm')}
                        try:
                            from .research_agent import TOOLS, validate
                            schema=next(t['function']['parameters'] for t in TOOLS if t['function']['name']==name)
                            validate(args,schema)
                            tools.execute(name,args)
                            repairs.append({'candidate_id':args['id'],'repair':'replayed_explicit_registration_without_inapplicable_RNA_fields'})
                        except Exception: continue
                    elif name=='finish': submissions.append(args)
        result=partial_result(tools,manifest.get('reason','incomplete'))
        accepted={}; rejected=[]
        for submission in submissions:
            try:
                from .research_agent import TOOLS, validate
                validate(submission,next(t['function']['parameters'] for t in TOOLS if t['function']['name']=='finish'))
                checked=tools.execute('finish',submission)
                accepted.update({f['candidate_id']:f for f in checked['findings']})
                rejected.extend(checked.get('rejected_findings',[]))
                result={**checked,'findings':list(accepted.values()),'rejected_findings':rejected}
                result['summary']='从已保存资料中恢复的候选调查清单；已逐条检查实体与来源引用，但未完成科学内容审核。'
                result['generated_by']='revalidated_saved_model_submission'
                result['gaps'].append('仅恢复保存的模型草稿，未重新检索；数字、结论和疾病适用性尚未科学核验。')
            except (ValueError,KeyError,TypeError): continue
        recovered={**manifest,'status':'partial','recovery_of':str(original.resolve()),'recovered_at':now(),'report_recovered':True,'reason':'saved_evidence_recovered_without_new_retrieval'}
        (revision/'manifest.json').write_text(dump(recovered))
        (revision/'result.json').write_text(dump(result))
        (revision/'sources.json').write_text(dump(sources))
        (revision/'events.jsonl').write_text(dump({'at':now(),'kind':'report_recovery','original_run':str(original.resolve()),'original_status':manifest['status'],'findings':len(result['findings']),'repairs':repairs})+'\n')
        (revision/'report.md').write_text(render(manifest['question'],recovered,result,tools.documents))
        return revision,result
    finally: db.close()
