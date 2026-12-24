"""Run from the repository root. Uses temporary git archives; never changes branches."""
import csv,json,subprocess,sys,tempfile,tarfile,io
from pathlib import Path
from statistics import mean
ROOT=Path(__file__).resolve().parent
cases=json.loads((ROOT/'benchmark_independent.json').read_text())
worker='''import json,sys,time
from matcher import components
from hybrid import hybrid_recommend
from quantity import add_quantities
cases=json.load(sys.stdin)
assert all(set(c['expected']+c['excluded']) <= set(components.name) for c in cases)
out=[]
for c in cases:
 t=time.perf_counter(); a=add_quantities(c['query'],hybrid_recommend(c['query'])); ms=(time.perf_counter()-t)*1000
 out.append([dict(zip(a.name,map(int,a.quantity))),ms])
print(json.dumps(out))'''
rows=[]
for version,sha in [('Exp4','4a9d003'),('Candidate',None)]:
 with tempfile.TemporaryDirectory() as d:
  if sha is None:
   predictions=json.loads(subprocess.check_output([sys.executable,'-c',worker],cwd=ROOT,input=json.dumps(cases),text=True))
  else:
   archive=subprocess.check_output(['git','archive',sha],cwd=ROOT)
   with tarfile.open(fileobj=io.BytesIO(archive)) as tar: tar.extractall(d)
   predictions=json.loads(subprocess.check_output([sys.executable,'-c',worker],cwd=d,input=json.dumps(cases),text=True))
 for c,(counts,ms) in zip(cases,predictions):
  a=set(counts); e=set(c['expected']); tp=len(a&e); p=tp/len(a) if a else float(not e); r=tp/len(e) if e else float(not a)
  rows.append(dict(version=version,id=c['id'],category=c['category'],precision=p,recall=r,f1=2*p*r/(p+r) if p+r else 0,exact=int(a==e),qty_correct=sum(counts.get(k)==v for k,v in c['quantities'].items()),qty_total=len(c['quantities']),excl_correct=len(set(c['excluded'])-a),excl_total=len(c['excluded']),ms=ms,missing='; '.join(sorted(e-a)),extra='; '.join(sorted(a-e)),predicted=json.dumps(counts)))
with (ROOT/'benchmark_requirements_results.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
for cat in ['ALL']+sorted({c['category'] for c in cases}):
 print('\n'+cat)
 for v in ['Exp4','Candidate']:
  rr=[r for r in rows if r['version']==v and (cat=='ALL' or r['category']==cat)]
  def ratio(k):
   n=sum(r[k+'_total'] for r in rr);return f'{sum(r[k+"_correct"] for r in rr)/n:.1%}' if n else 'N/A'
  print(f"{v} n={len(rr)} P={mean(r['precision'] for r in rr):.1%} R={mean(r['recall'] for r in rr):.1%} F1={mean(r['f1'] for r in rr):.1%} Exact={mean(r['exact'] for r in rr):.1%} Qty={ratio('qty')} Excl={ratio('excl')} Mean={mean(r['ms'] for r in rr):.2f}ms")
print('\nSaved benchmark_requirements_results.csv')
