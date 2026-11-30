#!/usr/bin/env python3
"""Compile the standalone C kernels on the host, validate F64 against FDT CSV,
quantify numerical errors, generate typed Zephyr inputs and expected outputs."""
import argparse, csv, ctypes as C, math, os, pathlib, subprocess, tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
Q=1<<20
VARIANTS=[(ca,ty) for ca in ('int','diff') for ty in ('f64','f32','q20')]
TYPES={'f64':C.c_double,'f32':C.c_float,'q20':C.c_int32}
def quant(x):
    n=math.floor(abs(x)*Q+0.5)
    n=-n if x<0 else n
    if not -(1<<31)<=n<(1<<31): raise ValueError('input out of Q12.20 range')
    return n

def cast(x,ty): return quant(x) if ty=='q20' else TYPES[ty](x).value

def run(lib,rows,ca,ty):
    T=TYPES[ty]
    class Params(C.Structure): _fields_=[(n,T) for n in ('Rv1','CT1','CT2')]
    class State(C.Structure): _fields_=[('p1',T),('p2',T)]+([('faults',C.c_uint32)] if ty=='q20' else [])
    f=getattr(lib,ca+'_'+ty); f.argtypes=[C.POINTER(T),C.POINTER(State),C.POINTER(Params),T]; f.restype=T
    s=State(cast(3,ty),cast(2,ty)); p=Params(*[cast(1,ty)]*3); ts=cast(.02,ty)
    data=[tuple(cast(float(r[k]),ty) for k in ('y1','y2','y3')) for r in rows]
    raw=[f((T*3)(*z),C.byref(s),C.byref(p),ts) for z in data]
    val=[x/Q if ty=='q20' else x for x in raw]
    ref=[float(r['r_'+ca]) for r in rows]
    if not all(math.isfinite(x) for x in val): raise RuntimeError('nonfinite output')
    err=[a-b for a,b in zip(val,ref)]
    maxerr=max(map(abs,err))
    if ty=='f64' and any(abs(e)>1e-9+1e-9*abs(r) for e,r in zip(err,ref)): raise RuntimeError('F64 differs from original FDT')
    faults=getattr(s,'faults',0)
    if faults: raise RuntimeError(f'{ca}/{ty}: {faults} arithmetic faults')
    def rms(x): return math.sqrt(sum(v*v for v in x)/len(x))
    pre=[v for v,r in zip(val,rows) if 1<=float(r['time'])<5]
    window=[v for v,r in zip(val,rows) if 6<=float(r['time'])<10]
    return data,raw,dict(max_abs_error=maxerr,rmse=rms(err),rms_pre=rms(pre),rms_window=rms(window),state_bytes=C.sizeof(State),parameter_bytes=C.sizeof(Params),arithmetic_faults=faults)

def lit(x,ty): return str(x) if ty=='q20' else float(x).hex()+('f' if ty=='f32' else '')
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--scenario',default='fV1_noise'); args=ap.parse_args()
    paths=sorted((ROOT/'datasets').glob('*.csv'))
    if args.scenario not in [p.stem for p in paths]: ap.error('unknown scenario')
    (ROOT/'results').mkdir(exist_ok=True)
    metrics=[]; header=['#ifndef VECTORS_H','#define VECTORS_H','#include <stdint.h>']
    with tempfile.TemporaryDirectory() as tmp:
        so=pathlib.Path(tmp)/'kernels.so'
        subprocess.run([os.environ.get('CC','cc'),'-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-ffp-contract=off','-fno-fast-math','-I'+str(ROOT/'include'),str(ROOT/'src/residual_generators.c'),'-o',str(so)],check=True)
        lib=C.CDLL(str(so))
        for path in paths:
            with path.open() as f: rows=list(csv.DictReader(f))
            if len(rows)!=1000: raise ValueError(f'{path}: expected 1000 samples')
            for ca,ty in VARIANTS:
                data,raw,m=run(lib,rows,ca,ty); metrics.append(dict(scenario=path.stem,variant=ca+'_'+ty,**m))
                if path.stem!=args.scenario: continue
                ctype={'f64':'double','f32':'float','q20':'int32_t'}[ty]
                if ca=='int':
                    header.append(f'static const {ctype} z_{ty}[1000][3] = {{')
                    header.extend('    {'+', '.join(lit(v,ty) for v in row)+'},' for row in data); header.append('};')
                header.append(f'static const {ctype} expected_{ca}_{ty}[1000] = {{')
                header.extend('    '+lit(v,ty)+',' for v in raw); header.append('};')
    header.extend(['#define N_SAMPLES 1000',f'#define DATASET_NAME "{args.scenario}"','#endif'])
    (ROOT/'include/vectors.h').write_text('\n'.join(header)+'\n')
    with (ROOT/'results/numerical.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(metrics[0])); w.writeheader(); w.writerows(metrics)
    print(f'Validated {len(metrics)} scenario/variant combinations; target vectors: {args.scenario}')
if __name__=='__main__': main()
