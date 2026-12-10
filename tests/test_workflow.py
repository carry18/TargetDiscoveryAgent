import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from target_agent.engine import assess, build_plan, load_evidence, review_evidence, run, verify
from target_agent.models import Evidence, Question
from target_agent.providers import clinical_trial, literature

EXAMPLES = Path(__file__).resolve().parents[1] / "target_agent/examples"


class FixtureClient:
    def __init__(self, payload):
        self.payload = payload
        self.urls = []

    def get(self, url):
        self.urls.append(url)
        return {"url": url, "retrieved_at": "fixture", "data": self.payload}


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.q = Question.from_dict(json.loads((EXAMPLES / "demo_question.json").read_text()))
        self.rows = json.loads((EXAMPLES / "demo_evidence.json").read_text())

    def test_qc_failure_and_cell_pseudoreplication_are_excluded(self):
        e = Evidence.from_dict(self.rows[-1])
        r = review_evidence(e, self.q)
        self.assertFalse(r["eligible"])
        self.assertIn("qc_failed", r["issues"])
        self.assertIn("insufficient_biological_replicates", r["issues"])
        self.assertIn("invalid_biological_replicate_unit", r["issues"])

    def test_context_mismatch_and_unknown_direction_are_not_support(self):
        row = copy.deepcopy(self.rows[0])
        e = Evidence.from_dict(row)
        result = assess([e], [review_evidence(e, self.q)], self.q)[0]
        self.assertEqual(result["supporting_groups"], 0)
        row["context"]["disease"] = "different disease"
        r = review_evidence(Evidence.from_dict(row), self.q)
        self.assertFalse(r["eligible"])
        self.assertIn("context_mismatch:disease", r["issues"])

    def test_repeated_source_does_not_inflate_independence(self):
        rows = [Evidence.from_dict(copy.deepcopy(self.rows[1])) for _ in range(2)]
        rows[1].kind = "literature"
        decisions = assess(rows, [review_evidence(e, self.q) for e in rows], self.q)
        self.assertEqual(decisions[0]["independent_source_groups"], 1)
        self.assertEqual(decisions[0]["supporting_groups"], 1)

    def test_conflict_requires_matched_intervention_and_phenotype(self):
        rows = [Evidence.from_dict(copy.deepcopy(x)) for x in self.rows[1:3]]
        result = assess(rows, [review_evidence(e, self.q) for e in rows], self.q)[0]
        self.assertEqual(result["status"], "conflicting_evidence")
        q = copy.deepcopy(self.q)
        q.intervention = "unknown"
        rows[1].intervention = "activate"
        result = assess(rows, [review_evidence(e, q) for e in rows], q)[0]
        self.assertNotEqual(result["status"], "conflicting_evidence")

    def test_invalid_numeric_and_unattributed_curated_records_rejected(self):
        for mutation in (lambda r: r["details"].update(effect_size=float("nan")),
                         lambda r: r["details"].update(adjusted_p_value=2),
                         lambda r: r.update(curator=""),
                         lambda r: r["quality"].update(biological_replicates=True),
                         lambda r: r.update(curated="true")):
            row = copy.deepcopy(self.rows[1])
            mutation(row)
            with self.assertRaises(ValueError):
                Evidence.from_dict(row)

    def test_offline_run_is_self_contained_and_tampering_detected(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch("target_agent.http.HTTPClient.get", side_effect=AssertionError("network forbidden")):
                root, manifest = run(self.q, folder, [EXAMPLES / "demo_evidence.json"], offline=True, synthetic=True)
            self.assertEqual(manifest["status"], "completed")
            self.assertEqual(verify(root), [])
            decisions = json.loads((root / "decisions.json").read_text())
            self.assertEqual(decisions[0]["status"], "conflicting_evidence")
            self.assertEqual(decisions[1]["eligible_records"], 0)
            artifact = next((root / "inputs").glob("*.json"))
            artifact.write_text("[]")
            self.assertTrue(verify(root))

    def test_import_is_validated_before_run(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "bad.json"
            source.write_text(json.dumps([self.rows[1], {"invalid": "row"}]))
            output = Path(folder) / "runs"
            with self.assertRaises(ValueError):
                run(self.q, output, [source], offline=True)
            self.assertFalse(output.exists())

    def test_identity_dependency_blocks_queries_after_lookup_failure(self):
        q = Question.from_dict({"disease": "disease", "candidates": ["EGFR"]})
        class FailingIdentity:
            def get(self, url):
                if "ensembl" in url:
                    raise TimeoutError("fixture failure")
                return {"url": url, "data": [], "retrieved_at": "fixture"}
        with tempfile.TemporaryDirectory() as folder:
            root, manifest = run(q, folder, client=FailingIdentity())
            steps = {s["id"]: s for s in json.loads((root / "plan.json").read_text())}
            self.assertEqual(steps["identity:EGFR"]["status"], "failed")
            self.assertEqual(steps["literature:EGFR"]["status"], "blocked")
            self.assertEqual(steps["clinical_trial:EGFR"]["status"], "blocked")
            self.assertEqual(manifest["status"], "partial")

    def test_planner_cannot_add_tools_or_bypass_identity_order(self):
        with self.assertRaises(ValueError):
            build_plan(self.q, False, ["Bash"])
        steps = build_plan(self.q, False, ["literature", "clinical_trial", "single_cell_discovery", "identity"])
        self.assertEqual(steps[1]["module"], "identity")


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.q = Question.from_dict({"disease": "lung cancer", "candidates": ["EGFR"], "intervention": "inhibit"})

    def test_paper_title_does_not_become_efficacy_evidence(self):
        client = FixtureClient({"hitCount": 20, "resultList": {"result": [{"id": "123", "source": "MED", "pmid": "123", "title": "EGFR inhibition cures everything"}]}})
        rows, result, _ = literature(client, self.q, "EGFR")
        self.assertEqual(rows[0].direction, "unknown")
        self.assertFalse(review_evidence(rows[0], self.q)["eligible"])
        self.assertTrue(result["truncated"])

    def test_empty_and_invalid_responses_are_distinct(self):
        rows, result, _ = clinical_trial(FixtureClient({"totalCount": 0}), self.q, "EGFR")
        self.assertEqual(rows, [])
        self.assertEqual(result["returned"], 0)
        with self.assertRaises(ValueError):
            clinical_trial(FixtureClient({"message": "backend error"}), self.q, "EGFR")

    def test_terminated_trial_is_not_automatically_opposing_evidence(self):
        client = FixtureClient({"totalCount": 1, "studies": [{"protocolSection": {
            "identificationModule": {"nctId": "NCT00000000", "briefTitle": "Fixture trial"},
            "statusModule": {"overallStatus": "TERMINATED", "whyStopped": "Funding"}
        }}]})
        rows, _, _ = clinical_trial(client, self.q, "EGFR")
        self.assertEqual(rows[0].direction, "unknown")
        self.assertEqual(rows[0].details["termination_reason"], "Funding")


if __name__ == "__main__":
    unittest.main()
