import unittest
from target_agent.disease_ontology import DiseaseOntology

class FakeHTTP:
    def __init__(self,obsolete=False): self.urls=[]; self.obsolete=obsolete
    def get(self,url):
        self.urls.append(url)
        term={'obo_id':'DOID:1324','iri':'http://purl.obolibrary.org/obo/DOID_1324','label':'lung cancer','description':['fixture definition'],'ontology_name':'doid','is_obsolete':self.obsolete}
        if '/search?' in url: data={'response':{'docs':[term],'numFound':1}}
        elif '/parents?' in url: data={'_embedded':{'terms':[]}}
        elif '/children?' in url: data={'_embedded':{'terms':[term]},'_links':{'next':{'href':'unused'}}}
        elif '/terms?' in url: data={'_embedded':{'terms':[term]}}
        else: data={'config':{'version':'fixture-version','versionIri':'fixture-version-iri'}}
        return {'data':data,'url':url,'retrieved_at':'fixture-time'}

class OntologyTests(unittest.TestCase):
    def test_alias_and_provenance(self):
        c=DiseaseOntology(client=FakeHTTP()); r=c.search('肺癌')
        self.assertTrue(r['alias_applied']); self.assertEqual(r['effective_query'],'lung cancer')
        self.assertEqual(r['provenance']['version'],'fixture-version')
    def test_hierarchy_and_invalid_identifier(self):
        c=DiseaseOntology(client=FakeHTTP()); r=c.term('DOID:1324')
        self.assertTrue(r['children']['truncated'])
        self.assertTrue(any('http%253A' in u for u in c.http.urls))
        with self.assertRaises(ValueError): c.term('https://example.com')
    def test_obsolete_term_rejected(self):
        with self.assertRaises(ValueError): DiseaseOntology(client=FakeHTTP(True)).term('DOID:1324')

class GuidanceTests(unittest.TestCase):
    def test_peers_require_real_common_parent_and_exclude_self(self):
        class FixtureOntology(DiseaseOntology):
            def term(self,doid):
                if doid=='DOID:1':
                    return {'id':doid,'parents':{'terms':[{'id':'DOID:2'}]},'children':{'terms':[{'id':'DOID:3'}]}}
                return {'id':doid,'parents':{'terms':[]},'children':{'terms':[{'id':'DOID:1'},{'id':'DOID:4'}],'truncated':True}}
        c=FixtureOntology(client=FakeHTTP())
        r=c.guide('DOID:1','DOID:2')
        self.assertEqual(r['peer_choices'],[{'id':'DOID:4'}])
        self.assertTrue(r['peer_truncated'])
        self.assertEqual(r['selection_status'],'requires_user_confirmation')
        with self.assertRaises(ValueError): c.guide('DOID:1','DOID:99')
