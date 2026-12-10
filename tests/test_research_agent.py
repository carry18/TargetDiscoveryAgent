import json
import tempfile
import unittest
from pathlib import Path
from target_agent.evidence_db import EvidenceDB
from target_agent.research_agent import ResearchAgent, ResearchTools, validate, TOOLS

class ScriptModel:
    model='synthetic-protocol-test'
    def __init__(self,responses): self.responses=iter(responses); self.history=[]
    def complete(self,messages,**kwargs):
        self.history.append(json.loads(json.dumps(messages)))
        return next(self.responses)

def call(i,name,args):
    return {'content':None,'tool_calls':[{'id':str(i),'type':'function','function':{'name':name,'arguments':json.dumps(args)}}]}

class AgentTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name); self.path=self.root/'db.sqlite'
        db=EvidenceDB(self.path)
        db.ingest({'schema_version':'1.0','documents':[{'id':'fixture:paper','title':'SYNTHETIC fixture','identifiers':{'fixture':'only'},'access_level':'abstract','retraction_status':'unknown','abstract':'Synthetic RNA decreased a synthetic endpoint.'}]})
        db.close()
    def tearDown(self): self.tmp.cleanup()
    def test_full_tool_loop_and_reference_validation(self):
        register={'id':'fixture:rna','label':'SYNTHETIC','kind':'mirna','identifier':'fixture:rna','identity_status':'synthetic','arm':'5p','maturation':'mature'}
        badfinish={'summary':'synthetic','findings':[{'candidate_id':'fixture:rna','role':'regulatory_rna','conclusion':'fixture only','source_ids':['invented'],'observation_ids':[],'direction':'unknown','limitations':'synthetic','next_experiment':'synthetic'}],'gaps':[]}
        goodfinish=json.loads(json.dumps(badfinish)); goodfinish['findings'][0]['source_ids']=['fixture:paper']
        m=ScriptModel([call(1,'search_evidence',{'query':'SYNTHETIC'}),call(2,'register_candidate',register),call(3,'finish',badfinish),call(4,'finish',goodfinish)])
        root,manifest=ResearchAgent(m,self.root/'runs',self.path).run('synthetic test')
        self.assertEqual(manifest['status'],'completed')
        last_tool=next(x for x in reversed(m.history[3]) if x['role']=='tool')
        self.assertIn('unresolved',last_tool['content'])
        self.assertIn('fixture:paper',(root/'report.md').read_text())
        self.assertNotIn('invented',json.loads((root/'result.json').read_text())['findings'][0]['source_ids'])
    def test_untrusted_tools_and_budget(self):
        m=ScriptModel([call(1,'Bash',{'command':'anything'})])
        root,manifest=ResearchAgent(m,self.root/'runs',self.path,max_calls=1).run('fixture')
        self.assertEqual(manifest['status'],'partial')
        self.assertIn('tool not allowed',(root/'events.jsonl').read_text())
    def test_exact_quote_gate(self):
        db=EvidenceDB(self.path); tools=ResearchTools(db,self.root)
        tools.execute('register_candidate',{'id':'fixture:rna','label':'synthetic','kind':'gene','identifier':'fixture','identity_status':'unknown'})
        tools.execute('read_document',{'document_id':'fixture:paper'})
        a={'subject':'fixture:rna','document_id':'fixture:paper','paragraph_id':'abstract','excerpt':'invented','predicate':'perturbation_effect','origin':'experimental','context':'synthetic','method':'synthetic','limitations':'fixture','independence_group':'fixture'}
        with self.assertRaises(ValueError): tools.execute('record_observation',a)
        a['excerpt']='Synthetic RNA decreased a synthetic endpoint.'
        result=tools.execute('record_observation',a)
        self.assertEqual(result['status'],'unreviewed')
        db.close()
    def test_schema_rejects_unknown_arguments_and_bool_integer(self):
        schema=next(t['function']['parameters'] for t in TOOLS if t['function']['name']=='search_literature')
        with self.assertRaises(ValueError): validate({'query':'x','limit':True},schema)
        with self.assertRaises(ValueError): validate({'query':'x','url':'http://example.com'},schema)
    def test_partial_report_preserves_source_backed_candidate(self):
        from target_agent.research_report import partial_result, render
        db=EvidenceDB(self.path); tools=ResearchTools(db,self.root)
        tools.execute('register_candidate',{'id':'fixture:gene','label':'SYNTHETIC GENE','kind':'gene','identifier':'fixture:ensembl','identity_status':'synthetic'})
        tools.sources['fixture:OT']={'data':{'disease':{'associatedTargets':{'rows':[{'score':0.5,'target':{'id':'fixture:ensembl','approvedSymbol':'SYNTHETIC'}}]}}}}
        result=partial_result(tools,'budget_exhausted')
        self.assertEqual(len(result['findings']),1)
        self.assertEqual(result['findings'][0]['source_ids'],['fixture:OT'])
        self.assertEqual(result['findings'][0]['direction'],'unknown')
        self.assertIn('SYNTHETIC GENE',render('fixture',{'status':'partial'},result,{}))
        with self.assertRaises(ValueError): tools.execute('finish',{'summary':'fixture','findings':[],'gaps':[]})
        db.close()
    def test_reserved_last_call_only_offers_finish(self):
        class CapturingModel(ScriptModel):
            def complete(self,messages,**kwargs):
                self.last_kwargs=kwargs
                return super().complete(messages,**kwargs)
        register={'id':'fixture:rna','label':'SYNTHETIC','kind':'gene','identifier':'fixture','identity_status':'unknown'}
        first={'content':None,'tool_calls':call(1,'register_candidate',register)['tool_calls']+call(2,'search_evidence',{'query':'SYNTHETIC'})['tool_calls']}
        finish={'summary':'fixture','findings':[{'candidate_id':'fixture:rna','role':'unclassified','conclusion':'fixture','source_ids':['fixture:paper'],'observation_ids':[],'direction':'unknown','limitations':'fixture','next_experiment':'fixture'}],'gaps':[]}
        model=CapturingModel([first,call(3,'finish',finish)])
        root,manifest=ResearchAgent(model,self.root/'runs',self.path,max_calls=3).run('fixture')
        self.assertEqual(manifest['status'],'completed')
        self.assertEqual([t['function']['name'] for t in model.last_kwargs['tools']],['finish'])
        self.assertEqual(model.last_kwargs['tool_choice']['function']['name'],'finish')
        self.assertEqual(manifest['tool_calls'],3)
    def test_large_batch_cannot_consume_reserved_synthesis_call(self):
        register={'id':'fixture:rna','label':'SYNTHETIC','kind':'gene','identifier':'fixture','identity_status':'unknown'}
        batch={'content':None,'tool_calls':call(1,'register_candidate',register)['tool_calls']+call(2,'search_evidence',{'query':'SYNTHETIC'})['tool_calls']+call(3,'search_evidence',{'query':'SYNTHETIC'})['tool_calls']}
        finish={'summary':'fixture','findings':[{'candidate_id':'fixture:rna','role':'unclassified','conclusion':'fixture','source_ids':['fixture:paper'],'observation_ids':[],'direction':'unknown','limitations':'fixture','next_experiment':'fixture'}],'gaps':[]}
        model=ScriptModel([batch,call(4,'finish',finish)])
        root,manifest=ResearchAgent(model,self.root/'runs',self.path,max_calls=3).run('fixture')
        self.assertEqual(manifest['status'],'completed')
        self.assertEqual(manifest['tool_calls'],3)
        self.assertIn('exploration budget exhausted',(root/'events.jsonl').read_text())
    def test_non_rna_registration_accepts_not_applicable_fields(self):
        args={'id':'fixture:protein','label':'SYNTHETIC','kind':'protein','identifier':'fixture','identity_status':'unknown','maturation':'not_applicable','arm':'not_applicable'}
        model=ScriptModel([call(1,'register_candidate',args),call(2,'finish',{'summary':'fixture','findings':[],'gaps':[]})])
        root,manifest=ResearchAgent(model,self.root/'runs',self.path).run('fixture')
        self.assertEqual(manifest['status'],'completed')
        self.assertNotIn('invalid enum',(root/'events.jsonl').read_text())
    def test_one_invalid_finding_does_not_discard_valid_finding(self):
        db=EvidenceDB(self.path); tools=ResearchTools(db,self.root)
        tools.execute('register_candidate',{'id':'fixture:gene','label':'SYNTHETIC','kind':'gene','identifier':'fixture','identity_status':'unknown'})
        tools.execute('read_document',{'document_id':'fixture:paper'})
        f={'candidate_id':'fixture:gene','role':'unclassified','conclusion':'fixture','source_ids':['fixture:paper'],'observation_ids':[],'direction':'unknown','limitations':'fixture','next_experiment':'fixture'}
        bad={**f,'candidate_id':'not_registered'}
        result=tools.execute('finish',{'summary':'fixture','findings':[f,bad],'gaps':[]})
        self.assertEqual(len(result['findings']),1)
        self.assertEqual(len(result['rejected_findings']),1)
        self.assertEqual(result['completion'],'partial')
        db.close()
