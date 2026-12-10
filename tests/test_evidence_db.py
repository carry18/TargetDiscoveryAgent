import copy
import tempfile
import unittest
from pathlib import Path
from target_agent.evidence_db import EvidenceDB

class EvidenceDBTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=EvidenceDB(Path(self.tmp.name)/'e.sqlite')
        self.bundle={'schema_version':'1.0','entities':[{'id':'demo:mir','kind':'mirna','label':'SYNTHETIC miRNA','taxon_id':9606,'identifiers':['demo:mir'],'maturation':'mature','arm':'5p','identity_status':'synthetic'}], 'documents':[{'id':'demo:doc','title':'SYNTHETIC fixture','identifiers':{'demo':'doc'},'access_level':'full_text','retraction_status':'unknown'}], 'observations':[{'id':'demo:obs','subject':'demo:mir','document':'demo:doc','predicate':'associated_with','origin':'predicted','independence_group':'demo:study','locator':{'paragraph':'demo'},'excerpt':'SYNTHETIC ONLY','context':{'disease':'synthetic'},'method':'synthetic fixture','resource_refs':['targetscan']}]}
    def tearDown(self):
        self.db.close(); self.tmp.cleanup()
    def test_duplicate_query(self):
        self.assertFalse(self.db.ingest(self.bundle)['duplicate'])
        self.assertTrue(self.db.ingest(self.bundle)['duplicate'])
        self.assertEqual(len(self.db.search('SYNTHETIC','predicted')),1)
        self.assertEqual(self.db.search('%'),[])
        self.assertEqual(self.db.search('SYNTHETIC','experimental'),[])
    def test_atomic_failure(self):
        b=copy.deepcopy(self.bundle); b['observations'][0]['subject']='missing'
        with self.assertRaises(Exception): self.db.ingest(b)
        self.assertEqual(self.db.export()['entities'],[])
        self.assertEqual(self.db.export()['events'],[])
    def test_no_forged_review(self):
        self.bundle['observations'][0]['human_review_status']='approved'
        with self.assertRaises(ValueError): self.db.ingest(self.bundle)
    def test_immutable_conflict(self):
        self.db.ingest(self.bundle)
        self.bundle['entities'][0]['label']='changed'
        with self.assertRaises(ValueError): self.db.ingest(self.bundle)
        self.assertEqual(self.db.export()['entities'][0]['label'],'SYNTHETIC miRNA')

    def test_retractions_rejected_atomically(self):
        for marker in ({'title':'[Retracted] Example'},
                       {'publication_types':{'pubType':['Retraction of Publication']}},
                       {'retraction_status':'flagged'}):
            with self.subTest(marker=marker):
                b=copy.deepcopy(self.bundle)
                b['documents'][0].update(marker)
                with self.assertRaisesRegex(ValueError, 'excluded retracted'):
                    self.db.ingest(b)
                self.assertEqual(self.db.export()['documents'],[])
                self.assertEqual(self.db.export()['entities'],[])
