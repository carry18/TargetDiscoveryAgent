"""Retrieval adapters return leads, never efficacy conclusions."""

from urllib.parse import urlencode, quote

from .models import Evidence


def _url(base, params):
    return base + "?" + urlencode(params)


def literature(client, q, target):
    query = f'"{target}" AND "{q.disease}"'
    url = _url("https://www.ebi.ac.uk/europepmc/webservices/rest/search", {
        "query": query, "format": "json", "resultType": "core", "pageSize": q.max_results,
    })
    raw = client.get(url)
    data = raw["data"]
    if "resultList" not in data or "hitCount" not in data:
        raise ValueError("unexpected Europe PMC response schema")
    records = data["resultList"].get("result", [])
    evidence = []
    for item in records:
        pmid = item.get("pmid")
        sid = f"PMID:{pmid}" if pmid else f"{item.get('source')}:{item['id']}"
        pub_types = item.get("pubTypeList", {}).get("pubType", [])
        evidence.append(Evidence(
            target=target, kind="literature", source_id=sid,
            source_url=f"https://europepmc.org/article/{quote(item.get('source', 'MED'))}/{quote(item['id'])}",
            claim=item.get("title", "Untitled record"), context=q.context(),
            independence_id=sid,
            limitations=["检索命中仅是线索；尚未核验全文、靶点实体、实验设计或效应方向。", "检索上下文不代表研究实际上下文。"],
            details={"query": query, "year": item.get("pubYear"), "doi": item.get("doi"), "publication_types": pub_types,
                     "is_open_access": item.get("isOpenAccess"), "abstract": item.get("abstractText", "")},
        ))
    return evidence, {"total_matches": data["hitCount"], "returned": len(records), "truncated": int(data["hitCount"]) > len(records)}, raw


def clinical_trial(client, q, target):
    # A supplied drug query is a user-provided mapping, not a verified mechanism assertion.
    terms = q.drug_queries.get(target, [target])
    term = " OR ".join('"' + x.replace('"', '') + '"' for x in terms)
    url = _url("https://clinicaltrials.gov/api/v2/studies", {
        "query.cond": q.disease, "query.term": term, "format": "json", "pageSize": q.max_results, "countTotal": "true",
    })
    raw = client.get(url)
    data = raw["data"]
    if "studies" not in data and data.get("totalCount") != 0:
        raise ValueError("unexpected ClinicalTrials.gov response schema")
    evidence = []
    for study in data.get("studies", []):
        p = study["protocolSection"]
        identification = p["identificationModule"]
        sid = identification["nctId"]
        status = p.get("statusModule", {})
        evidence.append(Evidence(
            target=target, kind="clinical_trial", source_id=sid,
            source_url=f"https://clinicaltrials.gov/study/{sid}",
            claim=identification.get("briefTitle", sid), context=q.context(), independence_id=sid,
            limitations=["注册记录命中不能证明药物靶点关系、疗效或靶点因果性。", "终止状态不自动解释为机制失败。"],
            details={"query_terms": terms, "mapping": "user_supplied_drugs" if target in q.drug_queries else "gene_text_search",
                     "status": status.get("overallStatus"), "termination_reason": status.get("whyStopped"),
                     "last_update": status.get("lastUpdatePostDateStruct"),
                     "phases": p.get("designModule", {}).get("phases", []),
                     "interventions": p.get("armsInterventionsModule", {}).get("interventions", []),
                     "conditions": p.get("conditionsModule", {}).get("conditions", []),
                     "primary_outcomes": p.get("outcomesModule", {}).get("primaryOutcomes", []),
                     "eligibility": p.get("eligibilityModule", {}), "results_available": study.get("hasResults", False)},
        ))
    return evidence, {"total_matches": data.get("totalCount"), "returned": len(evidence), "truncated": bool(data.get("nextPageToken"))}, raw


def single_cell_discovery(client, q, target=None):
    url = "https://api.cellxgene.cziscience.com/curation/v1/collections"
    raw = client.get(url)
    data = raw["data"]
    if not isinstance(data, list):
        raise ValueError("unexpected CELLxGENE collection-list schema")
    # Collection-title discovery is deliberately explicit about its limited recall.
    terms = [q.disease.casefold()] + ([q.tissue.casefold()] if q.tissue else [])
    matches = [c for c in data if any(t in (c.get("name", "") + " " + c.get("description", "")).casefold() for t in terms)]
    return [], {"collections_scanned": len(data), "matches": [
        {"collection_id": c.get("collection_id"), "name": c.get("name"), "doi": c.get("doi"),
         "url": f"https://cellxgene.cziscience.com/collections/{c.get('collection_id')}"}
        for c in matches[:q.max_results]], "total_matches": len(matches),
        "scope": "collection name/description substring discovery; no expression matrix or disease differential analysis"}, raw


def resolve_gene(client, q, target):
    raw = client.get(f"https://rest.ensembl.org/lookup/symbol/homo_sapiens/{quote(target, safe='')}?content-type=application/json")
    data = raw["data"]
    if not str(data.get("id", "")).startswith("ENSG") or data.get("object_type") != "Gene":
        raise ValueError("Ensembl did not return a human gene")
    return [], {"input_symbol": target, "ensembl_id": data["id"], "display_name": data.get("display_name"),
                "assembly": data.get("assembly_name"), "species": data.get("species")}, raw


PROVIDERS = {"literature": literature, "clinical_trial": clinical_trial,
             "single_cell_discovery": single_cell_discovery, "identity": resolve_gene}
