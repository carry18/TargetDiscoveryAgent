"""Deterministic coordinator, evidence store, quality gates and report writer."""

from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
import uuid

from .http import HTTPClient
from .models import Evidence, KINDS, digest
from .providers import PROVIDERS


def save_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_evidence(paths, candidates):
    loaded = []
    for path in paths:
        path = Path(path).resolve()
        raw = json.loads(path.read_text())
        if not isinstance(raw, list):
            raise ValueError(f"{path}: expected a JSON array of evidence records")
        for i, row in enumerate(raw):
            try:
                evidence = Evidence.from_dict(row)
                if evidence.target not in candidates:
                    raise ValueError(f"target {evidence.target} is not a candidate")
                # Provenance is assigned by the importer, never trusted from the input JSON.
                evidence.artifact = str(path)
                evidence.artifact_sha256 = file_hash(path)
                loaded.append(evidence)
            except (ValueError, TypeError) as exc:
                raise ValueError(f"{path} record {i}: {exc}") from exc
    return loaded


def review_evidence(e, q):
    issues = []
    if not e.curated:
        issues.append("unreviewed_retrieval_lead")
    for field in ("disease", "disease_id", "species", "tissue", "cell_type", "phenotype"):
        expected = getattr(q, field)
        if expected and str(e.context.get(field, "")).casefold() != expected.casefold():
            issues.append("context_mismatch:" + field)
    if q.intervention != "unknown" and e.intervention != q.intervention:
        issues.append("intervention_mismatch")
    if e.kind == "perturbation":
        if e.quality.get("qc_passed") is not True:
            issues.append("qc_failed")
        if e.quality.get("controls_present") is not True:
            issues.append("missing_controls")
        if e.quality.get("biological_replicates", 0) < q.min_biological_replicates:
            issues.append("insufficient_biological_replicates")
        if e.quality.get("replicate_unit") not in ("donor", "sample", "independent_culture", "animal"):
            issues.append("invalid_biological_replicate_unit")
        if e.context.get("phenotype") != e.details.get("phenotype"):
            issues.append("inconsistent_phenotype")
    return {"evidence_id": e.id, "eligible": not issues, "issues": issues}


def assess(evidence, reviews, q):
    by_review = {r["evidence_id"]: r for r in reviews}
    decisions = []
    for target in q.candidates:
        rows = [e for e in evidence if e.target == target]
        eligible = [e for e in rows if by_review[e.id]["eligible"]]
        groups = {}
        for e in eligible:
            groups.setdefault(e.independence_id, []).append(e)
        support = {k for k, v in groups.items() if any(e.direction == "supports" for e in v)}
        oppose = {k for k, v in groups.items() if any(e.direction == "opposes" for e in v)}
        # Conflict requires matched intervention + phenotype, not merely two different questions.
        strata = {}
        for e in eligible:
            key = (e.intervention, e.context.get("phenotype", ""))
            strata.setdefault(key, set()).add(e.direction)
        conflict = any("supports" in d and "opposes" in d for d in strata.values())
        covered = sorted({e.kind for e in eligible})
        missing = sorted(set(KINDS) - set(covered))
        decisions.append({
            "target": target, "status": "conflicting_evidence" if conflict else "evidence_available" if eligible else "needs_evidence",
            "retrieved_or_imported_records": len(rows), "eligible_records": len(eligible),
            "independent_source_groups": len(groups), "supporting_groups": len(support), "opposing_groups": len(oppose),
            "covered_dimensions": covered, "missing_dimensions": missing,
            "claim_evidence_ids": [e.id for e in eligible],
            "direction_strata": [{"intervention": k[0], "phenotype": k[1], "directions": sorted(v)} for k, v in strata.items()],
            "next_actions": (["复核同一干预与表型下的相反结果及条件差异。"] if conflict else []) +
                [f"补充并人工核验 {kind} 证据。" for kind in missing],
        })
    # This is an evidence completeness worklist, explicitly not a therapeutic efficacy score.
    return sorted(decisions, key=lambda d: (-len(d["covered_dimensions"]), -d["independent_source_groups"], d["target"]))


def build_plan(q, offline, module_order=None):
    modules = list(module_order or ("identity", "literature", "clinical_trial", "single_cell_discovery"))
    if sorted(modules) != sorted(PROVIDERS):
        raise ValueError("planner must return each supported module exactly once")
    # Identity is a hard predecessor regardless of any model-proposed ordering.
    modules.remove("identity")
    modules.insert(0, "identity")
    steps = [{"id": "import", "module": "import", "depends_on": [], "status": "pending"}]
    for module in modules:
        targets = [None] if module == "single_cell_discovery" else q.candidates
        for target in targets:
            steps.append({"id": f"{module}:{target or 'context'}", "module": module, "target": target,
                          "depends_on": [f"identity:{target}"] if target and module != "identity" else [],
                          "status": "pending", "offline": offline})
    steps.append({"id": "review", "module": "review", "depends_on": [s["id"] for s in steps], "status": "pending"})
    return steps


def _cell(value):
    return str(value).replace("|", "\\|").replace("\n", " ").replace("\r", " ")


def write_report(root, q, decisions, evidence, reviews, steps, synthetic):
    lines = [f"# 靶点研究报告：{q.disease}", "",
             "**合成数据演示：本报告不能作为真实生物学证据。**" if synthetic else "候选尽调原型；排序表示已核验证据覆盖度，不表示疗效或成药概率。", "",
             f"研究上下文：{json.dumps(q.context(), ensure_ascii=False)}", "",
             "## 候选工作清单", "",
             "|候选|状态|已核验维度|独立来源组|支持/反对组|", "|---|---|---|---|---|"]
    for d in decisions:
        lines.append(f"|{_cell(d['target'])}|{d['status']}|{', '.join(d['covered_dimensions']) or '无'}|{d['independent_source_groups']}|{d['supporting_groups']}/{d['opposing_groups']}|")
    lines += ["", "同一来源组跨模块只计为一组；独立性由人工提供的 independence_id 表达，尚未自动核查队列重叠。支持/反对由人工标注，系统不从标题或效应量正负号推断。", "",
              "## 执行状态与检索范围", "", "|任务|状态|说明|", "|---|---|---|"]
    for s in steps:
        lines.append(f"|{_cell(s['id'])}|{s['status']}|{_cell(json.dumps(s.get('result', s.get('error', s.get('reason', ''))), ensure_ascii=False))}|")
    lines += ["", "empty 仅代表这次限定查询没有返回记录；failed、blocked、skipped 均不代表不存在证据。检索有数量上限，不能解释为全面检索。", "",
              "## 结构化证据与审查", ""]
    review_by_id = {r["evidence_id"]: r for r in reviews}
    for e in evidence:
        r = review_by_id[e.id]
        lines += [f"### {e.id} · {_cell(e.target)} · {e.kind}", "", _cell(e.claim), "",
                  f"来源：{_cell(e.source_id)}；方向：{e.direction}；干预：{e.intervention}；人工核验：{e.curated}", "",
                  f"原始记录：`{e.artifact}`；SHA-256：`{e.artifact_sha256}`", "",
                  f"审查：{'eligible' if r['eligible'] else ', '.join(r['issues'])}", "",
                  "限制：" + "；".join(e.limitations or ["未提供额外限制，仍需核查研究质量。"]), ""]
    lines += ["## 缺口与后续实验", ""]
    for d in decisions:
        lines += [f"**{d['target']}**", ""] + [f"- {a}" for a in d["next_actions"]] + [""]
    lines += ["## 实现边界", "", "遗传、单细胞统计、扰动及安全性目前导入已分析的证据；未实现原始矩阵 QC/差异分析、GWAS 因果推断或自动药物靶点映射。CELLxGENE 在线接口仅发现数据集。",
              "", "审查是确定性字段、上下文和 QC 检查，不等于独立科学家审稿。重复数门槛是可配置的最低工作流门槛，不替代功效分析、统计显著性或实验设计。", ""]
    (root / "report.md").write_text("\n".join(lines))


def run(q, output_dir, evidence_paths=(), offline=False, refresh=False, synthetic=False, module_order=None, planner_record=None, client=None):
    # Validate all imported files before creating an execution directory.
    imported = load_evidence(evidence_paths, q.candidates)
    base = Path(output_dir).resolve()
    base.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
    root = base / run_id
    root.mkdir()
    for folder in ("artifacts", "logs", "inputs"):
        (root / folder).mkdir()
    save_json(root / "question.json", asdict(q))
    if planner_record:
        save_json(root / "inputs/planner.json", planner_record)
    steps = build_plan(q, offline, module_order)
    save_json(root / "plan.json", steps)
    evidence = {}
    client = client or HTTPClient(base / "cache", refresh=refresh)
    for step in steps[:-1]:
        step["started_at"] = datetime.now(timezone.utc).isoformat()
        if step["module"] == "import":
            for i, e in enumerate(imported):
                original = Path(e.artifact)
                dest = root / "inputs" / f"{e.artifact_sha256}.json"
                # Copy the exact validated bytes, and reject source changes during import.
                data = original.read_bytes()
                if hashlib.sha256(data).hexdigest() != e.artifact_sha256:
                    raise ValueError("evidence file changed during import")
                dest.write_bytes(data)
                e.artifact = str(dest.relative_to(root))
                evidence[e.id] = e
            step.update(status="success", result={"loaded": len(imported), "unique_records": len(evidence)})
        elif offline:
            step.update(status="skipped", reason="offline mode; no query performed")
        elif any(next(s for s in steps if s["id"] == dep)["status"] != "success" for dep in step["depends_on"]):
            step.update(status="blocked", reason="gene identity lookup failed; resolve symbol before retrieval")
        else:
            try:
                rows, result, raw = PROVIDERS[step["module"]](client, q, step.get("target"))
                path = root / "artifacts" / (digest(step["id"])[:20] + ".json")
                save_json(path, raw)
                for e in rows:
                    e.artifact = str(path.relative_to(root))
                    e.artifact_sha256 = file_hash(path)
                    evidence[e.id] = e
                count = result.get("returned", result.get("total_matches"))
                step.update(status="empty" if count == 0 else "success", result=result,
                            artifact=str(path.relative_to(root)))
            except Exception as exc:
                step.update(status="failed", error=f"{type(exc).__name__}: {exc}")
        step["finished_at"] = datetime.now(timezone.utc).isoformat()
        with (root / "logs/trace.jsonl").open("a") as stream:
            stream.write(json.dumps(step, ensure_ascii=False) + "\n")
        save_json(root / "plan.json", steps)
    rows = list(evidence.values())
    reviews = [review_evidence(e, q) for e in rows]
    decisions = assess(rows, reviews, q)
    steps[-1].update(status="success", result={"reviewed": len(rows), "eligible": sum(r["eligible"] for r in reviews)})
    save_json(root / "plan.json", steps)
    save_json(root / "review.json", reviews)
    save_json(root / "decisions.json", decisions)
    # Each decision claim links to actual evidence IDs. No unsupported biological recommendation is generated.
    save_json(root / "claims.json", [{"id": f"C-{i+1}", "target": d["target"], "claim": "Context-matched curated evidence is available for: " + ", ".join(d["covered_dimensions"]),
                                     "evidence_ids": d["claim_evidence_ids"]} for i, d in enumerate(decisions) if d["claim_evidence_ids"]])
    (root / "evidence.jsonl").write_text("".join(json.dumps(e.to_dict(), ensure_ascii=False) + "\n" for e in rows))
    with sqlite3.connect(root / "evidence.sqlite") as db:
        db.execute("CREATE TABLE evidence (id TEXT PRIMARY KEY, target TEXT, kind TEXT, source_id TEXT, payload TEXT)")
        db.executemany("INSERT INTO evidence VALUES (?, ?, ?, ?, ?)", [(e.id, e.target, e.kind, e.source_id, json.dumps(e.to_dict(), ensure_ascii=False)) for e in rows])
        db.execute("CREATE TABLE reviews (evidence_id TEXT PRIMARY KEY REFERENCES evidence(id), payload TEXT)")
        db.executemany("INSERT INTO reviews VALUES (?, ?)", [(r["evidence_id"], json.dumps(r)) for r in reviews])
    write_report(root, q, decisions, rows, reviews, steps, synthetic)
    failures = [s["id"] for s in steps if s["status"] in ("failed", "blocked")]
    manifest = {"run_id": run_id, "version": "0.1.0", "synthetic": synthetic, "offline": offline,
                "status": "partial" if failures else "completed", "failed_or_blocked_steps": failures,
                "files": {str(p.relative_to(root)): file_hash(p) for p in sorted(root.rglob("*")) if p.is_file()}}
    save_json(root / "manifest.json", manifest)
    return root, manifest


def verify(root):
    root = Path(root).resolve()
    manifest = json.loads((root / "manifest.json").read_text())
    errors = []
    for relative, expected in manifest["files"].items():
        path = (root / relative).resolve()
        if not path.is_relative_to(root) or not path.is_file() or file_hash(path) != expected:
            errors.append(f"artifact changed or missing: {relative}")
    rows = [json.loads(line) for line in (root / "evidence.jsonl").read_text().splitlines()]
    ids = {e["id"] for e in rows}
    for e in rows:
        artifact = (root / e["artifact"]).resolve()
        if not artifact.is_relative_to(root) or not artifact.is_file() or file_hash(artifact) != e["artifact_sha256"]:
            errors.append(f"broken evidence artifact: {e['id']}")
    for c in json.loads((root / "claims.json").read_text()):
        if not c["evidence_ids"] or not set(c["evidence_ids"]) <= ids:
            errors.append(f"unsupported claim: {c['id']}")
    return errors
