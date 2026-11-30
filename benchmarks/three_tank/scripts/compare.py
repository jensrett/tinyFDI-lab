#!/usr/bin/env python3
"""Join actual Renode measurements with numerical host evaluation."""
import csv, pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
R=ROOT/'results'
def read(p):
    with p.open() as f: return list(csv.DictReader(f))
metrics={(r['scenario'],r['variant']):r for r in read(R/'numerical.csv')}
rows=[]
for p in sorted(R.glob('renode_*.csv')):
    data=read(p)
    if len(data)!=6 or len({r['variant'] for r in data})!=6: raise ValueError(f'Incomplete {p}')
    base={r['variant']:float(r['instructions_per_sample']) for r in data}
    for r in data:
        m=metrics[r['scenario'],r['variant']]
        baseline=base[r['variant'].split('_')[0]+'_f64']
        rows.append(dict(**r,**{k:v for k,v in m.items() if k not in ('scenario','variant')},saving_vs_f64_percent=100*(1-float(r['instructions_per_sample'])/baseline)))
if not rows: raise SystemExit('No Renode results yet. Run tests/benchmark.robot first.')
with (R/'comparison.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(f'{"scenario":14} {"variant":12} {"instr/sample":>13} {"saving %":>10} {"max abs err":>13} {"state B":>8}')
for r in rows: print(f'{r["scenario"]:14} {r["variant"]:12} {float(r["instructions_per_sample"]):13.2f} {r["saving_vs_f64_percent"]:10.2f} {float(r["max_abs_error"]):13.5g} {r["state_bytes"]:>8}')
