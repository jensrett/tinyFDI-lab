"""TinyFDI EXP04: simulate the three-tank model and run original FDT modules."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from ResGen_MSO2_INT import ResGen_MSO2_INT
from ResGen_MSO2_DIFF import ResGen_MSO2_DIFF

TS = 0.02
TIME = np.arange(0, 20, TS)
PARAMS = dict(Rv1=1.0, Rv2=1.0, Rv3=1.0, CT1=1.0, CT2=1.0, CT3=1.0)
P0 = np.array([3., 2., 1.])
OUT = Path(__file__).resolve().parent / 'results_exp04'


def plant(p, q0, fV1=0., fT1=0., fT2=0., fV3=0.):
    p1, p2, p3 = p
    q1 = (p1-p2)/PARAMS['Rv1'] + fV1
    q2 = (p2-p3)/PARAMS['Rv2']
    q3 = p3/PARAMS['Rv3'] + fV3
    dp = np.array([(q0-q1)/PARAMS['CT1']+fT1,
                   (q1-q2)/PARAMS['CT2']+fT2,
                   (q2-q3)/PARAMS['CT3']])
    return dp, np.array([p1, q2, q0])


def simulate(fault=None, noise=0.):
    p = P0.copy()
    z = np.empty((len(TIME), 3), dtype=np.float64)
    for k, t in enumerate(TIME):
        q0 = 1.0 + 0.2*np.sin(0.5*t)
        faults = {fault: 0.1} if fault and 5 <= t < 10 else {}
        # RK4 with input/fault held constant over each sampling interval.
        a, z[k] = plant(p, q0, **faults)
        b, _ = plant(p + TS*a/2, q0, **faults)
        c, _ = plant(p + TS*b/2, q0, **faults)
        d, _ = plant(p + TS*c, q0, **faults)
        p += TS*(a+2*b+2*c+d)/6
    if noise:
        z += np.random.default_rng(42).normal(0, noise, z.shape)
    return z


def evaluate(z, generator):
    state = {'p1': float(P0[0]), 'p2': float(P0[1])}
    r = np.empty(len(z))
    for k, zk in enumerate(z):
        r[k], state = generator(zk, state, PARAMS, TS)
    return r


def rms(x):
    return np.sqrt(np.mean(x*x))


def main():
    OUT.mkdir(exist_ok=True)
    scenarios = [('nominal', None, 0.), ('fV1', 'fV1', 0.),
                 ('fT1', 'fT1', 0.), ('fT2', 'fT2', 0.),
                 ('fV3', 'fV3', 0.), ('noise', None, 0.001),
                 ('fV1_noise', 'fV1', 0.001)]
    rows = []
    for name, fault, noise in scenarios:
        z = simulate(fault, noise)
        ri = evaluate(z, ResGen_MSO2_INT)
        rd = evaluate(z, ResGen_MSO2_DIFF)
        active = ((TIME >= 5) & (TIME < 10)) if fault else np.zeros(len(TIME), dtype=bool)
        data = np.column_stack((TIME, z, ri, rd, active.astype(int)))
        np.savetxt(OUT / f'{name}.csv', data, delimiter=',',
                   header='time,y1,y2,y3,r_int,r_diff,fault_active', comments='', fmt='%.17g')
        fig, ax = plt.subplots(5, 1, figsize=(10, 10), sharex=True)
        for j, label in enumerate(['y1: pressure p1', 'y2: flow q2', 'y3: inflow q0']):
            ax[j].plot(TIME, z[:, j]); ax[j].set_ylabel(label)
        for a, r, label in [(ax[3], ri, 'INT [pressure]'), (ax[4], rd, 'DIFF [pressure/time]')]:
            a.plot(TIME, r); a.set_ylabel(label)
        for a in ax:
            if fault: a.axvspan(5, 10, color='orange', alpha=.15)
            a.grid(alpha=.25)
        ax[-1].set_xlabel('Time [s]')
        fig.suptitle(name); fig.tight_layout(); fig.savefig(OUT / f'{name}.png', dpi=140); plt.close(fig)
        pre = (TIME >= 1) & (TIME < 5)
        window = (TIME >= 6) & (TIME < 10)
        rows.append([name, rms(ri[pre]), rms(rd[pre]), rms(ri[window]), rms(rd[window])])
    import csv
    with (OUT/'summary.csv').open('w', newline='') as f:
        w = csv.writer(f); w.writerow(['scenario','int_rms_pre','diff_rms_pre','int_rms_window','diff_rms_window']); w.writerows(rows)
    print('Scenario       INT pre      DIFF pre     INT window   DIFF window')
    for row in rows:
        print(f'{row[0]:14s} ' + ' '.join(f'{v:12.5g}' for v in row[1:]))
    print(f'Results: {OUT}')

if __name__ == '__main__':
    main()
