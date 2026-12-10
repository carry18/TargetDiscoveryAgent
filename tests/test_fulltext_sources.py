"""Synthetic protocol fixtures, never scientific evidence."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from target_agent.fulltext_sources import retrieve,xml_structure,bioc_structure,html_structure

BODY='Synthetic experimental result. '*70
XML=('<article><front><article-meta><article-id pub-id-type="pmcid">PMC123</article-id><article-id pub-id-type="doi">10.1234/fixture</article-id><title-group><article-title>Synthetic fixture</article-title></title-group></article-meta></front><body><sec><title>Results</title><p>'+BODY+'</p></sec></body></article>').encode()

class FulltextSourcesTest(unittest.TestCase):
 def test_oai_wrapper_and_identity(self):
  s=xml_structure(b'<OAI-PMH><record><metadata>'+XML+b'</metadata></record></OAI-PMH>','PMC123','10.1234/fixture')
  self.assertEqual(s['title'],'Synthetic fixture')
  with self.assertRaisesRegex(ValueError,'identity_mismatch'):xml_structure(XML,'PMC456')
 def test_primary_doi_not_overwritten_by_peer_review(self):
  raw=XML.replace(b'</article>',b'<sub-article><front-stub><article-id pub-id-type="doi">10.1234/fixture.r001</article-id></front-stub></sub-article></article>')
  raw=raw.replace(b'<article>',b'<article xmlns="https://jats.nlm.nih.gov/ns/archiving/1.4/">',1)
  r=xml_structure(raw,'PMC123','10.1234/fixture')
  self.assertEqual(r['identifiers']['doi'],'10.1234/fixture')

 def test_metadata_not_success(self):
  with self.assertRaisesRegex(ValueError,'restricted_xml'):
   xml_structure(b'<article><!--publisher does not allow download--><front/></article>','PMC123')
 def test_fallback_preserves_trace_and_raw(self):
  def fake(url,timeout):
   if 'europepmc' in url:raise TimeoutError('synthetic timeout')
   return b'<OAI-PMH><metadata>'+XML+b'</metadata></OAI-PMH>',url,'application/xml'
  with tempfile.TemporaryDirectory() as d,patch('target_agent.fulltext_sources.request',side_effect=fake):
   r=retrieve('PMC123','10.1234/fixture',d)
   self.assertTrue(r['ok']);self.assertEqual(r['source'],'pmc_oai')
   self.assertEqual(r['attempts'][0]['status'],'network_error');self.assertTrue(Path(r['path']).exists())
 def test_identity_failure_stops_fallback(self):
  with patch('target_agent.fulltext_sources.request',return_value=(XML,'https://example.org','text/xml')) as req:
   r=retrieve('PMC456')
   self.assertFalse(r['ok']);self.assertEqual(r['status'],'identity_mismatch');self.assertEqual(req.call_count,1)
 def test_bioc_abstract_only_rejected(self):
  template='<collection><document><id>123</id><passage><infon key="section_type">{}</infon><offset>0</offset><text>'+BODY+'</text></passage></document></collection>'
  with self.assertRaisesRegex(ValueError,'insufficient_body'):bioc_structure(template.format('ABSTRACT').encode(),'PMC123')
  r=bioc_structure(template.format('RESULTS').encode(),'PMC123');self.assertEqual(r['paragraphs'][0]['section'],'RESULTS')
 def test_html_challenge_and_wrong_identity(self):
  with self.assertRaisesRegex(ValueError,'challenge_page'):
   html_structure(b'<title>Checking your browser - reCAPTCHA</title>','PMC123')
  h=('<meta name="citation_doi" content="10.1234/fixture"><article><h2>Results</h2><p>'+BODY+'</p></article>').encode()
  self.assertTrue(html_structure(h,doi='10.1234/fixture')['paragraphs'])
  with self.assertRaisesRegex(ValueError,'identity_mismatch'):html_structure(h,doi='10.1234/other')
 def test_main_requires_fulltext_sections_not_abstract_only(self):
  prefix='<meta name="citation_doi" content="10.1234/fixture"><main>'
  full=(prefix+'<h2>Methods</h2><p>'+BODY+'</p><h2>Results</h2><p>'+BODY+'</p></main>').encode()
  self.assertTrue(html_structure(full,doi='10.1234/fixture')['paragraphs'])
  abstract=(prefix+'<h2>Abstract</h2><p>'+BODY+'</p></main>').encode()
  with self.assertRaisesRegex(ValueError,'insufficient_body'):html_structure(abstract,doi='10.1234/fixture')

 def test_pdf_discovery_never_counts_as_fulltext(self):
  import json
  record={'message':{'DOI':'10.1234/fixture','link':[{'URL':'https://example.org/a.pdf','content-type':'application/pdf'}]}}
  with patch('target_agent.fulltext_sources.request',return_value=(json.dumps(record).encode(),'https://api.crossref.org','application/json')):
   r=retrieve(doi='10.1234/fixture')
   self.assertFalse(r['ok']);self.assertEqual(r['discovered_urls'][0]['format'],'pdf')

 @unittest.skipUnless(__import__("importlib.util",fromlist=["find_spec"]).find_spec("pypdf"),"optional PDF parser")
 def test_pdf_identity_and_magic(self):
  from target_agent.fulltext_sources import pdf_structure
  from types import SimpleNamespace
  fake=SimpleNamespace(pages=[SimpleNamespace(extract_text=lambda: '10.1234/fixture '+BODY)])
  with patch('pypdf.PdfReader',return_value=fake):
   self.assertEqual(pdf_structure(b'%PDF-fixture',doi='10.1234/fixture')['paragraphs'][0]['page'],1)
   with self.assertRaisesRegex(ValueError,'identity_unverified'):pdf_structure(b'%PDF-fixture',doi='10.1234/other')
   with self.assertRaisesRegex(ValueError,'not_pdf_response'):pdf_structure(b'<html>login</html>',doi='10.1234/fixture')
 def test_actual_pdf_not_misread_as_html_metadata_hint(self):
  structure=xml_structure(XML,'PMC123','10.1234/fixture')
  with patch('target_agent.fulltext_sources.request',return_value=(b'%PDF-fixture','https://example.org/_pdf','application/pdf')),patch('target_agent.fulltext_sources.pdf_structure',return_value=structure):
   r=retrieve(doi='10.1234/fixture',locations=[{'source':'fixture','url':'https://example.org/_pdf','format':'html'}])
   self.assertTrue(r['ok']);self.assertEqual(r['format'],'pdf');self.assertEqual(r['attempts'][0]['requested_format'],'html')

 def test_provided_oa_locations_skip_archive_and_metadata_requests(self):
  h=('<meta name="citation_doi" content="10.1234/fixture"><article><h2>Results</h2><p>'+BODY+'</p></article>').encode()
  with patch('target_agent.fulltext_sources.request',return_value=(h,'https://example.org/article','text/html')) as req:
   r=retrieve('PMC123','10.1234/fixture',locations=[{'source':'fixture_oa','url':'https://example.org/article','format':'html'}])
   self.assertTrue(r['ok']);self.assertEqual(r['source'],'fixture_oa_html');self.assertEqual(req.call_count,1)

 def test_cache_revalidated_without_network(self):
  with tempfile.TemporaryDirectory() as d,patch('target_agent.fulltext_sources.request') as req:
   (Path(d)/'article.xml').write_bytes(XML)
   r=retrieve('PMC123','10.1234/fixture',d)
   self.assertTrue(r['ok']);req.assert_not_called()


 def test_pmc_asset_links_do_not_include_main_pdf(self):
  from target_agent.fulltext_assets import extract,valid_file
  html='<a href="pdf/main.pdf">PDF</a><figure id="F1"><h2>Figure 1</h2><img src="https://cdn.ncbi.nlm.nih.gov/test.jpg"><figcaption>Fixture caption</figcaption></figure><a href="/articles/instance/123/bin/supplement.pdf">Supplementary PDF</a>'
  figs,sup=extract(html,'https://pmc.ncbi.nlm.nih.gov/articles/PMC123/')
  self.assertEqual(figs[0]['id'],'F1');self.assertEqual(figs[0]['caption'],'Fixture caption')
  self.assertEqual(len(sup),1)
  with self.assertRaisesRegex(ValueError,'asset_is_webpage'):valid_file(b'<html>login</html>','supplement',sup[0]['url'])
  with self.assertRaisesRegex(ValueError,'invalid_archive_asset'):valid_file(b'{"error":"access denied"}','supplement','https://example.org/supplement.xlsx')



class AcquisitionIntegrationTest(unittest.TestCase):
 def test_persisted_success_and_si_choice(self):
  import json
  from target_agent import fulltext_acquisition as a
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);base=root/'data/fulltext';base.mkdir(parents=True)
   (base/'batch_choice.json').write_text(json.dumps({'include_si':False}))
   with patch.object(a,'ROOT',root),patch.object(a,'BASE',base):
    c=a.connect();c.execute('INSERT INTO articles VALUES (?,?,?,?,?,?)',('fixture','Synthetic','10.1234/fixture','PMC123','pending',json.dumps({'document':{'id':'fixture'},'source_records':['synthetic']})));c.commit();row=dict(c.execute('select * from articles').fetchone());c.close()
    def result(pmc,doi,out,**kwargs):
     path=out/'article.xml';path.write_bytes(XML)
     return dict(ok=True,format='xml',source='synthetic',url='https://example.org/xml',path=str(path),sha256=a.sha(path),structure=xml_structure(XML,pmc,doi),attempts=[{'status':'verified_fulltext'}])
    with patch.object(a,'retrieve',side_effect=result),patch.object(a,'fetch') as fetch:
     self.assertEqual(a.acquire(row),'fulltext_obtained_assets_pending');fetch.assert_not_called()
    c=a.connect();saved=json.loads(c.execute('select payload from articles').fetchone()[0]);self.assertEqual(c.execute('select count(*) from assets').fetchone()[0],1);c.close()
    self.assertEqual(saved['source_records'],['synthetic']);self.assertEqual(saved['supplements_status'],'not_requested')
    self.assertEqual(saved['document']['id'],'fixture')

if __name__=='__main__':unittest.main()
