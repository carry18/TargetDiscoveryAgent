"""Refresh review snapshots while an existing extraction process progresses."""
import json,subprocess,sys,time
from pathlib import Path
root=Path(__file__).resolve().parents[1];out=root/'output/evidence_cards/full_library_v1';last=-1;unchanged=0
while True:
 n=sum(1 for _ in (out/'chunks').glob('*.json'))
 if n!=last:
  subprocess.run([sys.executable,str(root/'scripts/export_library_review.py')],cwd=root,check=True)
  last=n;unchanged=0
 else:unchanged+=1
 try:
  p=json.loads((out/'progress.json').read_text())
  if n>=p['total_chunks']:break
 except (OSError,ValueError):pass
 # Stop stale watcher after 30 minutes without progress; extraction resumes separately.
 if unchanged>=60:break
 time.sleep(30)
