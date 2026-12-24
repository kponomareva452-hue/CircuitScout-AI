"""Run from the CircuitScout repository root: python benchmark_unseen.py."""
import csv
import json
from pathlib import Path
from statistics import mean
from matcher import components, ai_recommend_components
from recommendation import recommend_components
from hybrid import hybrid_recommend
from quantity import add_quantities

ROOT = Path(__file__).resolve().parent
METHODS = {'Rules': lambda q: recommend_components(q, components),
           'TF-IDF': ai_recommend_components, 'Hybrid': hybrid_recommend}

def evaluate(cases):
    rows = []
    for case in cases:
        expected = set(case['expected'])
        excluded = set(case.get('excluded', []))
        for method, predict in METHODS.items():
            table = add_quantities(case['query'], predict(case['query']))
            counts = dict(zip(table.name, table.quantity))
            actual = set(counts)
            tp = len(actual & expected)
            p = tp / len(actual) if actual else float(not expected)
            r = tp / len(expected) if expected else float(not actual)
            quantities = case.get('quantities', {})
            rows.append(dict(id=case['id'], category=case['category'], method=method,
                precision=p, recall=r, f1=2*p*r/(p+r) if p+r else 0,
                exact=int(actual==expected), quantity_correct=sum(counts.get(k)==v for k,v in quantities.items()),
                quantity_total=len(quantities), exclusion_correct=len(excluded-actual), exclusion_total=len(excluded),
                missing='; '.join(sorted(expected-actual)), extra='; '.join(sorted(actual-expected)),
                predicted=json.dumps({k:int(v) for k,v in counts.items()})))
    return rows

def main():
    cases = json.loads((ROOT/'benchmark_unseen.json').read_text())
    catalogue = set(components.name)
    for c in cases:
        assert (set(c['expected']) | set(c.get('excluded',[]))) <= catalogue, c['id']
        assert set(c.get('quantities',{})) <= set(c['expected']), c['id']
    rows = evaluate(cases)
    with (ROOT/'benchmark_results.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    for group in ['ALL'] + sorted({c['category'] for c in cases}):
        print('\n'+group)
        for method in METHODS:
            rr=[r for r in rows if r['method']==method and (group=='ALL' or r['category']==group)]
            def ratio(a,b):
                n=sum(r[b] for r in rr)
                return f'{sum(r[a] for r in rr)/n:.1%}' if n else 'N/A'
            print(f"{method:8} n={len(rr):2} P={mean(r['precision'] for r in rr):.1%} R={mean(r['recall'] for r in rr):.1%} F1={mean(r['f1'] for r in rr):.1%} Exact={mean(r['exact'] for r in rr):.1%} Qty={ratio('quantity_correct','quantity_total')} Excl={ratio('exclusion_correct','exclusion_total')}")
    print('\nSaved benchmark_results.csv')
if __name__=='__main__': main()
