import json,sqlite3,tempfile,unittest
from pathlib import Path
from target_agent.gene_library import SCHEMA
from target_agent.library_cards import build_cards
class LibraryCardTests(unittest.TestCase):
 def test_cardinality_locators_and_no_fabricated_experiments(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);db=root/'db.sqlite';c=sqlite3.connect(db);c.executescript(SCHEMA)
   with c:
    c.execute('insert into entities values (?,?,?,?,?)',('HGNC:test','GENE1','test gene','test','{}'))
    for did,title in [('one','GENE1 &amp; context'),('two','Unmatched study')]:
     d=dict(id=did,title=title,retraction_status='unknown');c.execute('insert into documents values (?,?,?,?,?,?)',(did,title,'','','',json.dumps(dict(document=d))))
    c.execute('insert into mentions values (?,?,?,?,?,?,?)',('one','HGNC:test','GENE1','title','GENE1 & context','approved_symbol','exact_symbol_mention_pending_review'))
   c.close();result=build_cards(root,db);self.assertEqual(result['cards'],2);self.assertEqual(result['unaligned_source_cards'],1)
   cards=[json.loads(l) for l in (root/'output/library_cards/cards.jsonl').read_text().splitlines()];card=next(x for x in cards if x['entity'])
   self.assertEqual(card['evidence'][0]['offset'],0);self.assertEqual(card['review']['human_review_status'],'pending');self.assertTrue(all(v is None for v in card['experiment'].values()))
   build_cards(root,db);c=sqlite3.connect(db);self.assertEqual(c.execute('select count(*) from evidence_cards').fetchone()[0],2);c.close()
