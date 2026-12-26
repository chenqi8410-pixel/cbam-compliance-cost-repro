"""Independent recomputation for Paper A. All plant data are SYNTHETIC/ILLUSTRATIVE (virtual factories).
Regulatory constants were checked against OJ text (EUR-Lex): IR 2026/1740 (defaults, China), IR 2025/2620 (benchmarks),
IR 2025/2547 Annex VIII (EF/NCV/oxide/GWP/slope), Directive 2023/959 (CBAM factor), Decision 2026/1862 (CSCF).
EF_GRID is an illustrative round value (0.60 tCO2/MWh), NOT the regulatory country factor."""
from decimal import Decimal as D, ROUND_HALF_UP
import json
P = D('82.32')                     # 2026 Q3 certificate price, EUR (Commission); held constant for 2027-28 as an assumption
MU = {2026: D('0.10'), 2027: D('0.20'), 2028: D('0.30')}
CF = {2026: D('0.975'), 2027: D('0.95'), 2028: D('0.90')}
EF_GRID = D('0.60')
r2 = lambda x: x.quantize(D('0.01'), ROUND_HALF_UP)
# defaults (total) and benchmarks
DV = {'7207': D('3.169'), '7601': D('3.000'), '2523': D('1.420')}
BMB = {'7207C': D('1.364'), '7207E': D('0.066'), '7601K': D('1.423'), '2523': D('0.666')}
BMA = {'7207C': D('0.188'), '7207E': D('0.065'), '7601K': D('1.423'), '2523': D('0.000'),
       'pig': D('1.089'), 'sinter': D('0.086'), 'clinker': D('0.666')}
def certs(see, sefa, q): return (see - sefa) * q
def plants():
    # NX: BF-BOF billet; direct 2.34 t/t; 0.94 t pig iron/t, 1.0904 t sinter/t (own production)
    nx = dict(q=D(10000), dv='7207', b='7207C', dir=D('2.34'), ind=D(0), A='7207C', pre=[('pig', D('0.94')), ('sinter', D('1.0904'))])
    # YN: anode 0.42 t/t x 97.6% C x 3.664 ; PFC slope 0.104 x AEM 0.9615 kg CF4/t ; C2F6 = 0.057 x CF4 ; GWP 6630/11100
    cf4 = D('0.104') * D('0.9615')
    yn_dir = D('0.42') * D('0.976') * D('3.664') + cf4 * D('6.630') + cf4 * D('0.057') * D('11.100')
    yn = dict(q=D(5000), dv='7601', b='7601K', dir=yn_dir, ind=D(0), A='7601K', pre=[])
    # SD: cement, clinker factor 0.85; CaO 0.56355 t/t x 0.785 ; coal 0.11792 t/t x NCV x 94.6 ; electricity 0.08585 MWh/t
    def sd_dir(ncv): return D('0.56355') * D('0.785') + D('0.11792') * ncv * D('94.6') / 1000
    ncv_lab = D(5500) * D('4.1868') / 1000
    sd = dict(q=D(20000), dv='2523', b='2523', dir=sd_dir(ncv_lab), ind=D('0.08585') * EF_GRID, A='2523', pre=[('clinker', D('0.85'))],
              dir_default_ncv=sd_dir(D('25.8')))
    # default path uses the route of the default-value row (C) for Column B, per IR 2025/2620; actual path uses route E
    js = dict(q=D(5000), dv='7207', b='7207C', dir=D('0.69'), ind=D(0), A='7207E', pre=[])
    return dict(NX=nx, YN=yn, SD=sd, JS=js)
def run(y=2026, pl=None):
    out = {}
    for k, p in (pl or plants()).items():
        see_d = DV[p['dv']] * (1 + MU[y]); sefa_d = CF[y] * BMB[p['b']]
        sefa_a = CF[y] * (BMA[p['A']] + sum(m * BMA[c] for c, m in p['pre']))
        see_a = p['dir'] + p['ind']
        cd = certs(see_d, sefa_d, p['q']); ca = certs(see_a, sefa_a, p['q'])
        # status quo (evidence actually held): NX no precursor ledger; YN no PFC monitoring; SD no lab NCV, no clinker ledger
        if k == 'NX': sq = certs(see_a, CF[y] * BMA[p['A']], p['q'])
        elif k == 'YN': sq = None
        elif k == 'SD': sq = certs(p['dir_default_ncv'] + p['ind'], CF[y] * BMA[p['A']], p['q'])
        else: sq = ca
        sqc = min(cd, sq) if sq is not None else cd
        be = see_d - sefa_d + sefa_a - p['ind']
        out[k] = dict(SEE_default=see_d, SEFA_default=sefa_d, certs_default=cd, cost_default=r2(cd * P),
                      SEE_actual=see_a, direct=p['dir'], SEFA_actual=sefa_a, certs_actual=ca, cost_actual=r2(ca * P),
                      cost_statusquo=r2(sqc * P), statusquo_raw_actual=(r2(sq * P) if sq is not None else None),
                      saving=r2((cd - min(ca, cd)) * P), saving_pct=(100 * (cd - min(ca, cd)) / cd).quantize(D('0.1')),
                      breakeven_direct=be.quantize(D('0.0001')))
    return out
def fmt(o): return {k: {a: (str(b) if b is not None else None) for a, b in v.items()} for k, v in o.items()}
if __name__ == '__main__':
    res = {y: run(y) for y in (2026, 2027, 2028)}
    for y, o in res.items():
        print('==', y)
        for k, v in o.items():
            print(k, 'def', v['cost_default'], 'sq', v['cost_statusquo'], 'act', v['cost_actual'], 'save', v['saving'], v['saving_pct'], '% BE', v['breakeven_direct'], 'SEE_a', v['SEE_actual'].quantize(D('0.0001')), 'SEFA_a', v['SEFA_actual'].quantize(D('0.00001')))
    # levers (2026): value of each evidence item, computed as cost change when it is removed
    pl = plants(); b = run(2026)
    lev = {}
    lev['NX_pig_iron_ledger'] = r2(CF[2026] * D('0.94') * BMA['pig'] * pl['NX']['q'] * P)
    lev['NX_sinter_ledger'] = r2(CF[2026] * D('1.0904') * BMA['sinter'] * pl['NX']['q'] * P)
    lev['SD_clinker_ledger'] = r2(CF[2026] * D('0.85') * BMA['clinker'] * pl['SD']['q'] * P)
    lev['SD_lab_NCV'] = r2((pl['SD']['dir_default_ncv'] - pl['SD']['dir']) * pl['SD']['q'] * P)
    lev['NX_measured_direct_without_precursors_vs_default_cost'] = r2(certs(pl['NX']['dir'], CF[2026] * BMA['7207C'], pl['NX']['q']) * P)
    print('levers', {k: str(v) for k, v in lev.items()})
    # sensitivity (2026)
    sens = {}
    def s(label, k, **mod):
        pl = plants(); pl[k].update(mod); o = run(2026, pl)[k]; sens[label] = (str(o['cost_actual']), str(o['saving']))
    s('NX direct 2.0', 'NX', dir=D('2.0')); s('NX direct 2.8', 'NX', dir=D('2.8'))
    s('NX precursor ratios -10%', 'NX', pre=[('pig', D('0.846')), ('sinter', D('0.98136'))])
    for aem in ('0.2', '2.8'):
        c = D('0.104') * D(aem); s(f'YN AEM {aem}', 'YN', dir=D('0.42') * D('0.976') * D('3.664') + c * D('6.630') + c * D('0.057') * D('11.100'))
    c = D('0.104') * D('0.9615'); s('YN anode net consumption 0.45', 'YN', dir=D('0.45') * D('0.976') * D('3.664') + c * D('6.630') + c * D('0.057') * D('11.100'))
    for g in ('0.4', '0.8'): s(f'SD grid EF {g}', 'SD', ind=D('0.08585') * D(g))
    s('JS direct 0.08', 'JS', dir=D('0.08')); s('JS direct 1.0', 'JS', dir=D('1.0'))
    print('sens', sens)
    # golden example CN 7208, 1000 t
    for y in (2026, 2027, 2028):
        n = D('3.187') * (1 + MU[y]) - CF[y] * D('1.370'); print('golden', y, n, r2(n * 1000 * P))
    json.dump(dict(results={y: fmt(o) for y, o in res.items()}, levers={k: str(v) for k, v in lev.items()}, sensitivity=sens),
              open('recompute-results.json', 'w'), indent=1)
