import json,tempfile,unittest
from pathlib import Path
from target_agent.evidence_view import load_cards,chat_summary

class EvidenceViewTests(unittest.TestCase):
    def test_abstract_is_not_promoted_to_observation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            f={'candidate_id':'fixture:x','candidate_label':'SYNTHETIC','role':'unclassified','conclusion':'Synthetic conclusion.','source_ids':['fixture:doc'],'observation_ids':[],'direction':'unknown','limitations':'fixture','next_experiment':'fixture'}
            (p/'result.json').write_text(json.dumps({'findings':[f],'gaps':[]}))
            (p/'sources.json').write_text(json.dumps({'documents':{'fixture:doc':{'title':'Synthetic article','access_level':'abstract','abstract':'<p>fixture</p>','identifiers':{}}}}))
            r,c=load_cards(p)
            self.assertEqual(c[0]['counts']['located_observations'],0)
            self.assertEqual(c[0]['evidence'][0]['abstract'],' fixture ')
            self.assertIn('SYNTHETIC',chat_summary(r,c,'partial'))
    def test_snapshot_subject_mismatch_excluded(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            f={'candidate_id':'fixture:x','role':'unclassified','conclusion':'fixture','source_ids':['fixture:doc'],'observation_ids':['obs:1'],'direction':'unknown'}
            (p/'result.json').write_text(json.dumps({'findings':[f]}))
            (p/'sources.json').write_text(json.dumps({'documents':{'fixture:doc':{'title':'fixture'}}}))
            (p/'observations.json').write_text(json.dumps([{'id':'obs:1','document':'fixture:doc','subject':'other:subject'}]))
            _,cards=load_cards(p)
            self.assertEqual(cards[0]['counts']['located_observations'],0)
