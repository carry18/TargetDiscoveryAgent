"""Validated interchange objects; evidence direction is never inferred from titles."""

from dataclasses import asdict, dataclass, field
import hashlib
import json
import math

KINDS = ("genetic", "single_cell", "literature", "clinical_trial", "perturbation", "safety")
DIRECTIONS = ("supports", "opposes", "neutral", "unknown")
INTERVENTIONS = ("inhibit", "activate", "degrade", "unknown")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def required_text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


def nonnegative_int(value, name, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return value


@dataclass
class Question:
    disease: str
    candidates: list[str]
    species: str = "Homo sapiens"
    disease_id: str = ""
    tissue: str = ""
    cell_type: str = ""
    phenotype: str = ""
    intervention: str = "unknown"
    max_results: int = 5
    min_biological_replicates: int = 2
    drug_queries: dict = field(default_factory=dict)
    evidence_files: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data):
        q = cls(**data)
        for name in ("disease", "species"):
            setattr(q, name, required_text(getattr(q, name), name))
        for name in ("disease_id", "tissue", "cell_type", "phenotype"):
            if not isinstance(getattr(q, name), str):
                raise ValueError(f"{name} must be a string")
        if q.species != "Homo sapiens":
            raise ValueError("v0.1 supports Homo sapiens only; cross-species inference is disabled")
        if not isinstance(q.candidates, list) or not q.candidates or len(q.candidates) > 50:
            raise ValueError("provide 1–50 candidate gene symbols")
        q.candidates = list(dict.fromkeys(required_text(s, "candidate") for s in q.candidates))
        if any(not s.replace("-", "").replace(".", "").isalnum() for s in q.candidates):
            raise ValueError("candidate symbols must contain letters, digits, dots or hyphens")
        if q.intervention not in INTERVENTIONS:
            raise ValueError(f"intervention must be one of {INTERVENTIONS}")
        nonnegative_int(q.max_results, "max_results", 1)
        if q.max_results > 100:
            raise ValueError("max_results must be <= 100")
        nonnegative_int(q.min_biological_replicates, "min_biological_replicates", 2)
        if not isinstance(q.evidence_files, list) or any(not isinstance(p, str) for p in q.evidence_files):
            raise ValueError("evidence_files must be a list of paths")
        if not isinstance(q.drug_queries, dict):
            raise ValueError("drug_queries must map candidates to a list of drug names")
        for symbol, drugs in q.drug_queries.items():
            if symbol not in q.candidates or not isinstance(drugs, list) or not drugs:
                raise ValueError("drug_queries requires a candidate key and non-empty drug list")
            for drug in drugs:
                required_text(drug, "drug")
        return q

    def context(self):
        return {k: getattr(self, k) for k in ("disease", "disease_id", "species", "tissue", "cell_type", "phenotype", "intervention")}


@dataclass
class Evidence:
    target: str
    kind: str
    source_id: str
    source_url: str
    claim: str
    context: dict
    direction: str = "unknown"
    intervention: str = "unknown"
    curated: bool = False
    curator: str = ""
    independence_id: str = ""
    quality: dict = field(default_factory=dict)
    limitations: list[str] = field(default_factory=list)
    details: dict = field(default_factory=dict)
    artifact: str = ""
    artifact_sha256: str = ""

    @classmethod
    def from_dict(cls, data):
        e = cls(**data)
        for name in ("target", "source_id", "claim"):
            setattr(e, name, required_text(getattr(e, name), name))
        if e.kind not in KINDS or e.direction not in DIRECTIONS or e.intervention not in INTERVENTIONS:
            raise ValueError("invalid evidence kind, direction or intervention")
        if type(e.curated) is not bool:
            raise ValueError("curated must be a boolean")
        if e.curated:
            required_text(e.curator, "curator for curated evidence")
            required_text(e.independence_id, "independence_id for curated evidence")
        if not isinstance(e.context, dict) or not isinstance(e.quality, dict) or not isinstance(e.details, dict):
            raise ValueError("context, quality and details must be objects")
        if not isinstance(e.limitations, list) or any(not isinstance(x, str) for x in e.limitations):
            raise ValueError("limitations must be a list of strings")
        for name in ("disease", "species"):
            required_text(e.context.get(name), f"context.{name}")
        if e.kind == "perturbation":
            for name in ("qc_passed", "controls_present"):
                if type(e.quality.get(name)) is not bool:
                    raise ValueError(f"perturbation requires boolean quality.{name}")
            nonnegative_int(e.quality.get("biological_replicates"), "biological_replicates")
            required_text(e.quality.get("replicate_unit"), "replicate_unit")
            for name in ("experiment_id", "phenotype", "timepoint", "dose", "effect_scale", "analysis_method"):
                required_text(e.details.get(name), f"perturbation details.{name}")
            effect = e.details.get("effect_size")
            if type(effect) not in (int, float) or not math.isfinite(effect):
                raise ValueError("effect_size must be a finite number")
            p = e.details.get("adjusted_p_value")
            if p is not None and (type(p) not in (int, float) or not math.isfinite(p) or not 0 <= p <= 1):
                raise ValueError("adjusted_p_value must be null or a number in [0,1]")
        return e

    @property
    def id(self):
        # Different conditions from the same paper remain visible; exact retrieval duplicates collapse.
        return "E-" + digest({k: v for k, v in asdict(self).items() if k not in ("artifact", "artifact_sha256")})[:20]

    def to_dict(self):
        return {"id": self.id, **asdict(self)}
