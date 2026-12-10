"""Revalidate retained PDFs locally; promote only identity-verified article text."""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from target_agent.fulltext_acquisition import ROOT, connect, persist, atomic, now
from target_agent.fulltext_sources import pdf_structure


def main():
    c = connect()
    candidates = [dict(a) for a in c.execute("select * from assets where kind='fulltext_pdf_review_pending'")]
    results = []
    for a in candidates:
        row = dict(c.execute('select * from articles where id=?', (a['article_id'],)).fetchone())
        r = json.loads(row['payload'])
        result = dict(id=row['id'], path=a['path'])
        try:
            raw = (ROOT / a['path']).read_bytes()
            if hashlib.sha256(raw).hexdigest() != a['sha256']:
                raise ValueError('hash_mismatch')
            structure = pdf_structure(raw, doi=row['doi'], title=row['title'])
            if str(r.get('fulltext_status', '')).startswith('verified_'):
                result.update(status='already_verified')
            else:
                asset = json.loads(a['payload'])
                asset.update(kind='fulltext_pdf', identity_status='verified', method='local_candidate_revalidation')
                structure.update(source='retained_pdf_revalidated', source_url=asset.get('source_url'), format='pdf', raw_sha256=a['sha256'])
                structure_path = Path(a['path']).parent.parent / 'article_structure.json'
                atomic(ROOT / structure_path, structure)
                r['assets'] = [x for x in r.get('assets', []) if x.get('path') != a['path']] + [asset]
                r.update(status='fulltext_obtained_assets_pending', fulltext_status='verified_pdf', source='retained_pdf_revalidated', structure_path=str(structure_path), figures_status='pending_assets', supplements_status='publisher_assets_pending', candidate_pdf_validated_at=now())
                persist(row, r, r['assets'])
                result.update(status='verified_pdf', pages=len(structure['paragraphs']))
        except Exception as e:
            result.update(status='review_pending', reason=str(e))
        results.append(result)
    c.close()
    atomic(ROOT / 'output/full_library_acquisition/candidate_pdf_validation.json', results)
    print(json.dumps(results, ensure_ascii=False))


if __name__ == '__main__':
    main()
