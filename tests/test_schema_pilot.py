import unittest
from target_agent.schema_pilot import validate

class ContractPilotTests(unittest.TestCase):
    def setUp(self):
        self.docs={'D1':{'paragraphs':['p1']}}
        self.row={'id':'O1','kind':'perturbation','source_document_id':'D1','locator':{'paragraph_id':'p1'},'status':'incomplete','missing_fields':['design']}
    def test_unknown_is_valid_without_fabrication(self):
        self.assertEqual(validate(self.row,self.docs),[])
    def test_rejects_forged_human_review(self):
        self.row['status']='human_reviewed'
        self.assertIn('human_review_requires_trusted_actor',validate(self.row,self.docs))
    def test_missing_controls_blocks_complete_observation(self):
        self.row['status']='extracted'
        self.assertIn('missing_design:controls',validate(self.row,self.docs))
    def test_rejects_unresolved_source_and_locator(self):
        self.row['source_document_id']='D2'
        self.assertIn('unresolved_source',validate(self.row,self.docs))
        self.row['source_document_id']='D1';self.row['locator']['paragraph_id']='fake'
        self.assertIn('unresolved_locator',validate(self.row,self.docs))
    def test_rejects_invalid_statistics(self):
        self.row['effect']={'p_value':2,'ci_lower':4,'ci_upper':1}
        self.assertIn('invalid:p_value',validate(self.row,self.docs))
        self.assertIn('invalid_ci',validate(self.row,self.docs))
    def test_rejects_unsupported_relation_and_extra_fields(self):
        self.row['hypothesis_relation']='supports';self.row['invented']=1
        self.assertIn('assessment_requires_separate_hypothesis',validate(self.row,self.docs))
        self.assertIn('unknown_fields',validate(self.row,self.docs))
