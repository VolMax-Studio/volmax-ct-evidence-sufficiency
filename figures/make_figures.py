"""Regenerates the three showcase figures from the frozen demonstration receipts ONLY.

Usage (from the repository root):  python -I figures/make_figures.py --expect-sha256 <checker digest>

What is plotted, and its status
  * observed samples        : read from demo/<case>/receipt.json (channel A contract: BAND z/e or ADC codes/lsb)
  * witness parameters      : read from the same receipts; every witness is re-proved by the frozen checker (ctrig/checker.py,
                              anchored by --expect-sha256) and its rigorous margin enclosure [mlo, mhi] is taken from that report
  * certificate bounds      : the checker's alive-leaf margin range (lower bound over the whole admissible domain)
  * simulated trajectories  : the frozen reduced CT model integrated numerically (RK4, 64 sub-steps per sample) for the witness
                              parameters. These are NUMERICAL trajectories for display, not rigorous bounds. As a traceability
                              check the script asserts that each simulated secondary sample lies inside its observation band.
No curve is invented or fitted. Numbers behind the figures are written to figures/figure_data.json.
"""
import sys, json, math, argparse
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ctrig'))
import checker as CK

FS = 1920.0; W = 2 * math.pi * 60.0; PICKUP = 25.0
BLUE, ORANGE, PINK, BLACK, GREY, SKY = '#0072B2', '#E69F00', '#CC79A7', '#000000', '#6B6B6B', '#56B4E9'


def style():
    plt.rcParams.update({'font.size': 8, 'axes.labelsize': 8, 'axes.titlesize': 8, 'xtick.labelsize': 7, 'ytick.labelsize': 7,
                         'legend.fontsize': 7, 'legend.frameon': False, 'axes.spines.top': False, 'axes.spines.right': False,
                         'xtick.direction': 'out', 'ytick.direction': 'out', 'axes.titlelocation': 'left', 'axes.titleweight': 'normal',
                         'savefig.dpi': 400, 'savefig.bbox': 'tight', 'svg.fonttype': 'path', 'font.family': 'DejaVu Sans'})


def hx(s): return float.fromhex(s)


def load(case):
    rec = json.loads((ROOT / 'demo' / case / 'receipt.json').read_text())
    return rec, rec['contract']


def run_checker(rec, anchor):
    rep = CK.check(rec, expect_sha256=anchor)
    assert rep['anchor']['anchored'] and rep['accepted'], rep['verdict']
    return rep


def ip_fn(t, th):
    I, XR, a = th[0], th[1], th[2]
    return math.sqrt(2.0) * I * (np.sin(W * t + a) - math.sin(a) * np.exp(-W * t / XR))


def simulate(th, n, sub=64):
    """frozen reduced single-valued CT model, RK4 (same scheme as the frozen reference simulator); returns (ip, y) at t_k=k/FS"""
    I, XR, a, x0, kap, ik = th[:6]; dt = 1.0 / FS / sub
    F = lambda x: x * (1.0 + x ** 6)
    F0 = F(x0); x = x0
    ts = np.arange(0, 2 * n * sub + 1) * (dt / 2.0); ipg = ip_fn(ts, th)
    y = np.empty(n + 1); y[0] = ipg[0] - ik * (F(x) - F0)
    for s in range(n * sub):
        i0, i1, i2 = ipg[2 * s], ipg[2 * s + 1], ipg[2 * s + 2]
        k1 = kap * (i0 - ik * (F(x) - F0)); k2 = kap * (i1 - ik * (F(x + 0.5 * dt * k1) - F0))
        k3 = kap * (i1 - ik * (F(x + 0.5 * dt * k2) - F0)); k4 = kap * (i2 - ik * (F(x + dt * k3) - F0))
        x = x + dt / 6.0 * (k1 + 2 * k2 + 2 * k3 + k4)
        if (s + 1) % sub == 0: y[(s + 1) // sub] = ipg[2 * (s + 1)] - ik * (F(x) - F0)
    return ipg[::2 * sub].copy(), y


def fc_series(ip):
    """FC_ZP: causal 32-sample full-cycle DFT fundamental RMS, zeros before t=0 (same indexing as the checker)"""
    n = len(ip); out = np.zeros(n); e = np.exp(-2j * np.pi * np.arange(32) / 32)
    for k in range(n):
        acc = 0j
        for i in range(32):
            idx = k - 31 + i
            if idx >= 0: acc += ip[idx] * e[i]
        out[k] = 2.0 / 32 * abs(acc) / math.sqrt(2.0)
    return out


def rms_series(ip):
    n = len(ip); out = np.zeros(n)
    for k in range(n): out[k] = math.sqrt(sum(ip[i] ** 2 for i in range(max(0, k - 31), k + 1)) / 32.0)
    return out


def observed(con):
    ch = con['channels']['A']
    if ch.get('mech', 'BAND') == 'BAND':
        z = [None if v is None else hx(v) for v in ch['z']]; e = hx(ch['e']); return z, [e] * len(z), 'BAND'
    L = hx(ch['lsb']); z = [None if q is None else q * L for q in ch['codes']]; return z, [L / 2.0] * len(z), 'ADC'


def theta_of(w): return [hx(v) for v in w['theta']]


def panel(ax, s): ax.text(-0.16, 1.04, s, transform=ax.transAxes, fontsize=9, fontweight='bold', va='bottom')


def tms(n): return np.arange(n + 1) / FS * 1e3


def check_in_band(y, z, half, tag):
    for k, (a, b) in enumerate(zip(y, z)):
        if b is not None: assert abs(a - b) < half[k] * 1.0000001, (tag, k, a, b, half[k])


# ------------------------------------------------------------------ figure 1: case 3
def fig1(rec, con, rep, D):
    n = con['n']; z, half, _ = observed(con); t = tms(n); wl = rec['witnesses']
    cols = [BLUE, ORANGE, PINK]; mk = ['o', 's', '^']
    labs = ['State 1', 'State 2', 'State 3']
    ths = [theta_of(w) for w in wl]; sim = [simulate(th, n) for th in ths]
    for (ip, y), w in zip(sim, wl): check_in_band(y, z, half, w['tag'])
    fig, ax = plt.subplots(2, 2, figsize=(7.2, 5.4), constrained_layout=True)
    a = ax[0, 0]; panel(a, 'a')
    kk = [k for k in range(n + 1) if z[k] is not None]
    a.plot(t[kk], [z[k] for k in kk], 'o', color=BLACK, ms=2.6, label='Observed samples (all 65)', zorder=3)
    for (ip, y), c, l in zip(sim, cols, labs): a.plot(t, y, '-', color=c, lw=1.0, label=l + ' (simulated)', zorder=2)
    a.set_xlabel('Time (ms)'); a.set_ylabel('Secondary current (A)'); a.set_title('One observed record, three simulated states', loc='left')
    a.set_ylim(-100, 46); a.legend(loc='lower left', ncol=1, fontsize=6.5, handlelength=1.4); a.margins(x=0.03)
    b = ax[0, 1]; panel(b, 'b'); e = half[0]
    for (ip, y), c, l, m in zip(sim, cols, labs, mk): b.plot(t, (y - np.array([0 if v is None else v for v in z])) * 1e3, m + '-', color=c, ms=2.2, lw=0.6, label=l)
    b.axhline(e * 1e3, color=GREY, ls='--', lw=0.9); b.axhline(-e * 1e3, color=GREY, ls='--', lw=0.9)
    b.set_ylim(-175, 175); b.text(0.99, 0.985, 'declared band $\\pm$%.0f mA (3 LSB)' % (e * 1e3), transform=b.transAxes, ha='right', va='top', fontsize=6.5, color=GREY)
    b.set_xlabel('Time (ms)'); b.set_ylabel('Simulated minus observed (mA)'); b.set_title('All states lie inside the declared band', loc='left'); b.margins(x=0.03)
    c_ = ax[1, 0]; panel(c_, 'c')
    for (ip, y), c, l, th in zip(sim, cols, labs, ths):
        c_.plot(t, ip, '-', color=c, lw=1.0, label='%s: $I$=%.2f A, X/R=%.1f, $x_0$=%+.2f' % (l, th[0], th[1], th[3]))
    c_.set_xlabel('Time (ms)'); c_.set_ylabel('Primary current, secondary-referred (A)'); c_.set_title('The primary current is not unique', loc='left')
    c_.set_ylim(-85, 58); c_.legend(loc='lower left', fontsize=6.3, handlelength=1.4); c_.margins(x=0.03)
    pd1 = float(max(np.max(np.abs(sim[i][0] - sim[j][0])) for i in range(3) for j in range(i)))
    c_.text(0.02, 0.985, 'max. difference between the three: %.2f A' % pd1, transform=c_.transAxes, ha='left', va='top', fontsize=6.5, color=GREY)
    d = ax[1, 1]; panel(d, 'd')
    mrg = [(w['mlo'], w['mhi']) for w in rep['witnesses']]; lb = rep['alive_margin_range'][0]
    for i, ((lo, hi), c, l, m) in enumerate(zip(mrg, cols, labs, mk)):
        d.plot([i], [0.5 * (lo + hi)], m, color=c, ms=6); d.vlines(i, lo, hi, color=c, lw=1.5)
    d.axhline(lb, color=BLACK, lw=1.2); d.axhline(0, color=GREY, lw=0.8, ls=':')
    d.text(2.45, lb + 0.08, 'certified lower bound $+$%.3f A\n(whole admissible domain)' % lb, ha='right', va='bottom', fontsize=6.5)
    d.text(2.45, 0.05, 'trip threshold (margin 0)', ha='right', va='bottom', fontsize=6.3, color=GREY)
    d.set_xticks([0, 1, 2]); d.set_xticklabels(labs); d.set_xlim(-0.5, 2.5); d.set_ylim(-0.05, max(h for _, h in mrg) * 1.12)
    d.set_ylabel('FC_ZP decision margin (A)'); d.set_title('Three margins above a certified global bound', loc='left')
    D['fig1'] = dict(case='case3_nonunique_states_one_decision', verdict=rep['verdict'], witnesses=[dict(tag=w['tag'], I_A=th[0], XR=th[1], alpha_rad=th[2], x0=th[3], margin_enclosure_A=[lo, hi]) for w, th, (lo, hi) in zip(wl, ths, mrg)],
                     certified_lower_bound_A=lb, band_halfwidth_A=e, n_leaves=rep['n_leaves'], max_abs_residual_mA=[float(np.max(np.abs((s[1] - np.array([0 if v is None else v for v in z]))))) * 1e3 for s in sim],
                     max_primary_difference_A=float(max(np.max(np.abs(sim[i][0] - sim[j][0])) for i in range(3) for j in range(i))))
    return fig


# ------------------------------------------------------------------ figure 2: case 4b
def fig2(rec, con, rep, D):
    n, nobs = con['n'], con['nobs']; z, half, _ = observed(con); t = tms(n); w = rec['witnesses'][0]; th = theta_of(w)
    ip, y = simulate(th, n); check_in_band(y, z, half, w['tag']); fc = fc_series(ip)
    dm = {k: [hx(v[0]), hx(v[1])] for k, v in con['domain'].items()}
    mlo, mhi = [(x['mlo'], x['mhi']) for x in rep['witnesses']][0]; lb = rep['alive_margin_range'][0]
    fig = plt.figure(figsize=(7.2, 5.6), constrained_layout=True); gs = fig.add_gridspec(2, 2)
    a = fig.add_subplot(gs[0, :]); panel(a, 'a')
    a.axvspan(t[nobs], t[n], color='#EDEDED', zorder=0); a.text(0.5 * (t[nobs] + t[n]), 0.97, 'no observations declared', transform=a.get_xaxis_transform(), ha='center', va='top', fontsize=6.5, color=GREY)
    a.plot(t, ip, '-', color=BLUE, lw=1.1, label='Primary current (simulated witness)')
    a.plot(t, y, '-', color=ORANGE, lw=1.1, label='Secondary current (simulated witness)')
    kk = [k for k in range(n + 1) if z[k] is not None]
    a.plot(t[kk], [z[k] for k in kk], 'o', color=BLACK, ms=2.6, label='Observed secondary samples (k $\\leq$ %d)' % nobs, zorder=3)
    a.set_xlabel('Time (ms)'); a.set_ylabel('Current, secondary-referred (A)'); a.set_title('Saturation distorts the secondary; the observations stop at %.1f ms' % t[nobs], loc='left')
    a.set_ylim(-48, 58); a.legend(loc='lower left', fontsize=6.5, handlelength=1.4, ncol=1); a.margins(x=0.02)
    b = fig.add_subplot(gs[1, 0]); panel(b, 'b')
    b.plot(t, fc, '-', color=BLUE, lw=1.1, label='FC_ZP estimate of the simulated witness')
    b.axhline(PICKUP, color=GREY, ls=':', lw=1.0); b.axhline(PICKUP + lb, color=BLACK, lw=1.0)
    b.text(0.02, 0.985, 'dotted: pickup 25 A\nsolid: certified bound %.2f A on the peak\nfor every admissible state' % (PICKUP + lb), transform=b.transAxes, va='top', ha='left', fontsize=6.5, linespacing=1.3)
    b.set_xlabel('Time (ms)'); b.set_ylabel('FC_ZP fundamental RMS (A)'); b.set_title('Decision quantity and its certified bound', loc='left'); b.set_ylim(0, 36); b.margins(x=0.02)
    b.legend(loc='lower right', fontsize=6.5, handlelength=1.4)
    c = fig.add_subplot(gs[1, 1]); panel(c, 'c'); c.axis('off')
    txt = ('Declared assumptions (receipt contract)\n'
           'Model: reduced single-valued CT, $F(x)=x+x^7$\n'
           '$I$  in [%.2f, %.2f] A\nX/R in [%.2f, %.2f]\n$\\alpha$ in [0, 2$\\pi$] rad\n$x_0$ in [%+.2f, %+.2f]\n$\\kappa$ = 4, $I_k$ = 0.5 (fixed)\n'
           'Channel A: $\\pm$%.0f mA band, %d samples\nDecision: FC_ZP, pickup 25 A, horizon %d samples\n\n'
           'Rigorous result (checker, anchored)\nVerdict %s; %d leaves, sign proven on each\nCertified margin $\\geq$ +%.3f A on the whole domain\nShown witness margin: [%.4f, %.4f] A\n\n'
           'Not rigorous: the plotted waveforms and the\nFC_ZP curve are numerical simulations.') % (dm['I'][0], dm['I'][1], dm['XR'][0], dm['XR'][1], dm['x0'][0], dm['x0'][1], half[0] * 1e3, nobs + 1, n, rep['verdict'], rep['n_leaves'], lb, mlo, mhi)
    c.text(0.0, 1.0, txt, transform=c.transAxes, va='top', ha='left', fontsize=7, linespacing=1.35)
    D['fig2'] = dict(case='case4b_tight_bounds_certified', verdict=rep['verdict'], domain=dm, band_halfwidth_A=half[0], nobs=nobs, n=n, certified_lower_bound_A=lb, witness_margin_enclosure_A=[mlo, mhi],
                     witness_theta=th[:4], max_abs_primary_minus_secondary_A=float(np.max(np.abs(ip - y))), max_fc_of_simulated_witness_A=float(np.max(fc)), n_leaves=rep['n_leaves'])
    return fig


# ------------------------------------------------------------------ figure 3: case 6
def fig3(rec, con, rep, D):
    n = con['n']; z, half, _ = observed(con); L = 2 * half[0]; t = tms(n); wl = rec['witnesses']; ths = [theta_of(w) for w in wl]
    sim = [simulate(th, n) for th in ths]
    for (ip, y), w in zip(sim, wl): check_in_band(y, z, half, w['tag'])
    cols = [BLUE, ORANGE]; labs = ['State A (trip side)', 'State B (no-trip side)']; mk = ['o', 's']
    fig, ax = plt.subplots(2, 2, figsize=(7.2, 5.4), constrained_layout=True)
    a = ax[0, 0]; panel(a, 'a'); codes = np.array([q for q in con['channels']['A']['codes']])
    a.step(t, codes, where='mid', color=BLACK, lw=1.0, label='Shared ADC record (integer codes)')
    for (ip, y), c, l, m in zip(sim, cols, labs, mk): a.plot(t, y / L, m, color=c, ms=3.6, mfc='none', label=l + ' (simulated)')
    a.set_xlabel('Time (ms)'); a.set_ylabel('Secondary current (ADC counts)'); a.set_title('One identical ADC record', loc='left'); a.legend(loc='upper left', fontsize=6.3, handlelength=1.4); a.margins(0.03); a.set_ylim(-40, 1250)
    b = ax[0, 1]; panel(b, 'b'); zz = np.array(z, float)
    for (ip, y), c, l, m in zip(sim, cols, labs, mk): b.plot(t, (y - zz) / L, m + '-', color=c, ms=3, lw=0.6, label=l)
    b.axhline(0.5, color=GREY, ls='--', lw=0.9); b.axhline(-0.5, color=GREY, ls='--', lw=0.9)
    b.text(0.99, 0.97, 'quantisation bin edges $\\pm$0.5 LSB', transform=b.transAxes, ha='right', va='top', fontsize=6.5, color=GREY)
    b.set_xlabel('Time (ms)'); b.set_ylabel('Simulated minus recorded (LSB)'); b.set_title('Both states reproduce every code', loc='left'); b.set_ylim(-0.62, 0.62); b.margins(x=0.03)
    c_ = ax[1, 0]; panel(c_, 'c')
    for (ip, y), c, l, th, m in zip(sim, cols, labs, ths, mk): c_.plot(t, ip, m + '-', color=c, ms=3, lw=0.8, label='%s: $I$=%.2f A, X/R=%.1f' % (l, th[0], th[1]))
    c_.set_xlabel('Time (ms)'); c_.set_ylabel('Primary current, secondary-referred (A)'); c_.set_title('Two slightly different primary currents', loc='left'); c_.legend(loc='lower right', fontsize=6.3, handlelength=1.4); c_.margins(0.03)
    c_.text(0.02, 0.97, 'max. difference: %.3f A' % float(np.max(np.abs(sim[0][0] - sim[1][0]))), transform=c_.transAxes, ha='left', va='top', fontsize=6.5, color=GREY)
    d = ax[1, 1]; panel(d, 'd'); mrg = [(w['mlo'], w['mhi']) for w in rep['witnesses']]
    for i, ((lo, hi), c, m) in enumerate(zip(mrg, cols, mk)):
        d.plot([i], [0.5 * (lo + hi) * 1e3], m, color=c, ms=7); d.vlines(i, lo * 1e3, hi * 1e3, color=c, lw=1.5)
        d.text(i, 0.5 * (lo + hi) * 1e3 + (0.9 if lo > 0 else -0.9), '%+.2f mA' % (0.5 * (lo + hi) * 1e3), ha='center', va='bottom' if lo > 0 else 'top', fontsize=7)
    d.axhline(0, color=BLACK, lw=1.0); d.set_xticks([0, 1]); d.set_xticklabels(['State A\n(trip side)', 'State B\n(no-trip side)']); d.set_xlim(-0.6, 1.6); d.set_ylim(-9, 9)
    d.set_ylabel('RMS_ZP decision margin (mA)'); d.set_title('Opposite decisions from the same record', loc='left')
    D['fig3'] = dict(case='case6_R2_exact_ADC_conflict', verdict=rep['verdict'], lsb_A=L, witnesses=[dict(tag=w['tag'], I_A=th[0], XR=th[1], alpha_rad=th[2], x0=th[3], margin_enclosure_A=[lo, hi]) for w, th, (lo, hi) in zip(wl, ths, mrg)],
                     max_abs_residual_LSB=[float(np.max(np.abs((s[1] - zz) / L))) for s in sim], max_primary_difference_A=float(np.max(np.abs(sim[0][0] - sim[1][0]))))
    return fig


def build(anchor):
    style(); D = {'checker_source_sha256': CK.source_sha256(), 'environment': CK.environment()}; figs = {}
    for name, case, fn in (('fig1', 'case3_nonunique_states_one_decision', fig1), ('fig2', 'case4b_tight_bounds_certified', fig2), ('fig3', 'case6_R2_exact_ADC_conflict', fig3)):
        rec, con = load(case); rep = run_checker(rec, anchor); figs[name] = fn(rec, con, rep, D)
    return figs, D


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--expect-sha256', required=True); args = p.parse_args()
    assert CK.source_sha256() == args.expect_sha256, 'checker anchor mismatch'
    figs, D = build(args.expect_sha256); out = ROOT / 'figures'
    names = {'fig1': 'figure1_different_states_one_decision', 'fig2': 'figure2_distorted_measurement_certified_decision', 'fig3': 'figure3_identical_adc_record_opposite_decisions'}
    for k, f in figs.items():
        for ext in ('png', 'svg'): f.savefig(out / (names[k] + '.' + ext))
    (out / 'figure_data.json').write_text(json.dumps(D, indent=1, sort_keys=True) + '\n'); print('wrote', ', '.join(names.values()))
