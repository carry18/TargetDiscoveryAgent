import csv,json,sqlite3,tempfile,unittest
from pathlib import Path
from target_agent.gene_library import build
class GeneLibraryTests(unittest.TestCase):
 def test_mentions_are_not_claims_and_unmatched_are_retained(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);ref=p/'hgnc.tsv'
   with ref.open('w') as f:
    w=csv.DictWriter(f,fieldnames=['hgnc_id','symbol','name','locus_type','status','alias_symbol','prev_symbol'],delimiter='\t');w.writeheader()
    for eid,sym,name in [('HGNC:1','EGFR','epidermal growth factor receptor'),('HGNC:2','MALAT1','metastasis associated lung adenocarcinoma transcript 1'),('HGNC:3','MET','MET proto-oncogene'),('HGNC:4','MIR21','microRNA 21')]:w.writerow(dict(hgnc_id=eid,symbol=sym,name=name,locus_type='test',status='Approved',alias_symbol='',prev_symbol=''))
   corpus=[dict(document=dict(id='doc1',title='EGFR and hsa-miR-21-5p',abstract='MET and MALAT1 were examined.',retraction_status='unknown')),dict(document=dict(id='doc2',title='Unmapped study')),dict(document=dict(id='doc3',title='[Retracted] EGFR study'))]
   (p/'docs.json').write_text(json.dumps(corpus));s=build(p/'docs.json',ref,p/'db.sqlite');self.assertEqual(s['documents'],2);self.assertEqual(s['excluded'],1)
   c=sqlite3.connect(p/'db.sqlite');self.assertEqual(c.execute("select status from mentions where surface='MET'").fetchone()[0],'ambiguous_short_or_common_symbol')
   self.assertIn('pending',c.execute("select status from mentions where surface='hsa-miR-21-5p'").fetchone()[0]);self.assertEqual(c.execute('pragma foreign_key_check').fetchall(),[])
   self.assertEqual(s['scientific_status'],'mentions_only_not_support');c.close()
