# CT-DSE-01 S0.4 - Proof obligations, audited against the actual checker implementation

Scope: `ctrig/checker.py` only (the trusted checker; source SHA-256 is given in `CHECKER_IDENTITY.md`). Line numbers refer to that exact file.
**Status of everything below: hand proofs by the same author who wrote the checker. They have not been machine-checked and have not been reviewed by anyone else.
Passing numerical tests is evidence for the absence of gross errors, never a proof of soundness (the tests are listed next to each obligation only so that R5 can see what has been tried).**

Notation. x = lambda/lambda_k; F(x) = x + x^7; F'(x) = 1 + 7x^6 >= 1; F''(x) = 42 x^5. d = x - x0; g(d;x0) = F(x0+d) - F(x0); g is strictly increasing in d with dg/dd >= 1.
For one channel: d' = kappa (ip - ik g(d;x0)), d(0) = 0; observed output y = ip - ik g. D = 1/(1920 sub) is the sub-step length, ip(t) = sqrt2 I [sin(wt+a) - sin a exp(-wt/XR)], w = 2 pi 60.
Parameters (I, XR, a, x0, kappa, ik, x0b) range over the box of a leaf; they are independent in the enclosure (dependencies are dropped, which only widens).

## What changed in S0.4 relative to S0.3 (audit result)

| PO | S0.3 status | S0.4 audit result |
|---|---|---|
| PO-1 a-priori inclusion | S0.3 text said "Picard-type inflation, checked in arb", but `run_channel` had **no verified strict inclusion** | **Gap in the S0.3 proof, closed in S0.4**: `_step` (l.165-203) iterates a strict inclusion test Phi(E) subset int(E) and returns `None` (fail-closed) when it cannot be verified |
| PO-2 two-trajectory step | S0.3 omitted the `F'(x) e''` term of `h''` and used signed-rate region bounds | **Gap in the S0.3 proof, closed in S0.4** (curvature remainder Tc, below). **No numerical S0.3 violation was found** (see `out/enclosure_sampling_probe.json`, `out/r4_trajectory_soundness_result.json`: 0 violations for S0.3 and for S0.4 on 120 random boxes); the S0.3 defect is a proof gap, not an observed numerical failure |
| PO-3 ip between samples | correct | re-derived, unchanged |
| PO-4 g-range | correct | re-derived, unchanged |
| PO-5 ip range on a box | correct | re-derived, unchanged |
| PO-6 margin Lipschitz | statement only, "R4 should re-derive" | derived below with norm inequalities (retained as requested) |
| PO-7 L2 continuation | statement with unproved bootstrap step | continuation argument completed below (hand proof) |
| PO-8 partition | structural | unchanged; coverage is now checked before any numerics |
| new PO-9 verdict logic | - | verdict precedence and fail-closed semantics (R4-02, R4-04) |
| new PO-10 witness inclusion | - | exact rational strict-interior inclusion (R4-01) |

The proposer kernel (`ctrig.c`, `kernel.py`, `search.py`) is **untrusted and was not changed** except for one schema adaptation in `search.py::contract()` (pad `z` to `n+1` entries with `None`, so that the proposer emits the strict S0.4 contract). It almost certainly shares the S0.3 proof gap of PO-1/PO-2 (same step formula); that is irrelevant for trust because every exclusion and inclusion is re-derived by the checker, and out of scope for this gate.

---------------------------------------------------------------------------------------------------------------------------------------------

## PO-1 / PO-2 / PO-4. Trajectory enclosure of one channel (`_step`, `run_channel`, `g_range`)

**Claim.** `run_channel` returns, for every sample j, intervals (gl,gh) and (yl,yh) such that for **every** parameter vector in the box, g(d(t_j);x0) in [gl,gh] and y_j in [yl,yh]; or it returns (-inf,+inf) for all samples from the first sub-step on which a verified enclosure could not be built (`lost`, l.208-217). In the lost case no exclusion and no inclusion can fire (`Chan.excluded`/`included` treat non-finite ends as "no information", l.113-121).

**Induction hypothesis.** At the start of a sub-step [t0,t1], t1 - t0 = D, every solution d (every parameter) satisfies d(t0) in [a,b]. Initially a = b = 0.0 (d(0) = 0 exactly for every parameter).

**(i) rate bound.** For an interval E = [el,eh] and d in E: g(d;x0) in [g(el;x0), g(eh;x0)] (monotone in d), hence g in [gl,gh] with gl = lower end of `g_range(xl,xh,el)`, gh = upper end of `g_range(xl,xh,eh)` (range over x0 in [xl,xh]). With ik > 0 (schema stage, l.373) and `hull` = enclosure of ip over the sub-step, `rate` (l.173-175) returns [Rl,Rh] containing kappa(ip - ik g) for all parameters and all d in E. (Ball arithmetic in `ka*(hull-ik*ball(gl,gh))` handles all sign cases.)

**(ii) PO-4 `g_range`.** For fixed d, dg/dx0 = F'(x0+d) - F'(x0) = 7[(x0+d)^6 - x0^6]; for d >= 0 this is negative iff x0 < -d/2 (|x0+d| < |x0|) and zero only at d = 0 or x0 = -d/2, hence g is decreasing then increasing in x0 with its minimum at x0 = -d/2, value F(d/2) - F(-d/2) = 2F(d/2) (F odd). For d < 0 the roles of min and max swap. The extreme over [xl,xh] is therefore at an endpoint or at -d/2 when that point lies inside; `g_range` takes endpoints plus the interior critical value (l.74-82, comparison `xl <= -0.5*d <= xh` is exact in floating point). Tested: `tests/test_f1_rounding.py` (directed-rounding conversion), `out/r4_trajectory_soundness_result.json`.

**(iii) strict a-priori inclusion (new in S0.4, closes S0.3 gap).** Let E = [el,eh] with el < a, b < eh be chosen by the loop l.180-188 and suppose
`lo2 = dn(a + D min(0,Rl)) > el` and `hi2 = up(b + D max(0,Rh)) < eh`, where [Rl,Rh] = rate(E). Then every solution with d(t0) in [a,b] stays in E on [t0,t1]. Proof: suppose a solution leaves E, and let t* be the first time with d(t*) in {el,eh}; say d(t*) = eh. On [t0,t*] d in E so d' <= Rh, hence d(t*) <= d(t0) + (t*-t0) max(0,Rh) <= b + D max(0,Rh) <= hi2 < eh, contradiction. The case el is symmetric. (Used: t* - t0 <= D; `up`/`dn` are outward roundings.) If no E passes within 10 growths of the padding, `_step` returns `None`.

**(iv) lower and upper scheme with curvature remainder.** Let e(t) be the solution **of the same parameter vector** with e(t0) = a. By monotone dependence on the initial condition of a scalar ODE with Lipschitz right-hand side, d(t1) >= e(t1) for every d(t0) in [a,b], and e stays in E by (iii) (since a in [a,b]).
 - Integral of ip: the average of ip over the sub-step equals ip(t_mid) + r, |r| <= M2 D^2/24 (midpoint rule remainder), with M2 >= sup|ip''| (PO-3). `ipm = ip_ball(mid) +- Rr`, `Rr = up(M2 D^2/24)` (l.208, 212). `hull = ip_ball(mid) +- Sh`, `Sh = M1 D/2` bounds ip over the whole sub-step because |ip'| <= M1.
 - Average of h(s) = g(e(s);x0): trapezoid rule, (1/D) int h = (h(t0)+h(t1))/2 - D^2 h''(xi)/12 for h in C^2, so avg h <= (h(t0)+h(t1))/2 + D^2 max|h''|/12.
   h(t0) = g(a;x0) <= gaa (l.195). e(t1) <= a + D Rh (rate bound on E), and g is increasing in d, so h(t1) <= g(a + D Rh; x0) <= gab (l.195, `d1 = up(a + D Rh)`).
 - Curvature remainder: h' = F'(x) e', h'' = F''(x) e'^2 + F'(x) e''. On E, |x| <= |x0| + |e| <= mxE (l.190), so F' <= G1 = 1 + 7 mxE^6, F'' <= G2 = 42 mxE^5. |e'| <= Cr = max(|Rl|,|Rh|). e'' = kappa (ip' - ik F'(x) e'), so |e''| <= kappa_hi (M1 + ik_hi G1 Cr) = Lr (l.192). Hence max|h''| <= G2 Cr^2 + G1 Lr and the remainder is `Tc = D^2 (G2 Cr^2 + G1 Lr)/12` (l.193). **This is the term that S0.3 omitted** (S0.3 bounded h'' as if e'' were zero).
 - Therefore avg g(e) <= Gav = (gaa+gab)/2 + Tc and, since ik > 0, e(t1) = a + D kappa (avg ip - ik avg g) >= a + D dn(kappa (ipm - ik Gav)) = an (l.197). The upper scheme is the mirror image: u(t0) = b, u(t1) >= b + D Rl so g(u(t1)) >= g(d0) >= gbb, avg g(u) >= Gl = (gba+gbb)/2 - Tc, u(t1) <= bn (l.199-201). Because d(t1) in [e(t1), u(t1)] for every parameter, d(t1) in [an,bn], which proves the induction hypothesis for the next sub-step.

**(v) at samples.** With ip enclosure `ip_ball(2 j sub)` (PO-5) and g in [g_range(a)[0], g_range(b)[1]], y = ip - ik g is enclosed by ball arithmetic (l.218-219).

**What is *not* covered / residual risks of this obligation.** (a) The proof treats `dn`, `up` as correct outward roundings of arb balls (trust base T1/T2). (b) The loop over 10 paddings may fail for strongly saturating boxes: this is a precision loss (fail-closed), never an unsoundness; test shows 6/60 random boxes and 25/60 high-curvature stress boxes lost (`out/r4_trajectory_soundness_result.json`; width ratio S0.4/S0.3 median 1.00-1.04). (c) Not independently reviewed.
Evidence (not proof): `tests/test_r4_trajectory_soundness.py` (120 random boxes against a DOP853 oracle, 0 violations for S0.4; S0.3 also 0 violations - no S0.3 counterexample was found), `out/enclosure_sampling_probe.json`.

## PO-3. ip between samples; PO-5. ip range on a box (`ip_ball`, `_phi_range`)

PO-3: |ip''| = sqrt2 I w^2 |sin(wt+a) + sin a exp(-wt/XR)/XR^2| <= sqrt2 I w^2 (1 + 1/XR^2) <= M2, |ip'| <= sqrt2 I w (1 + 1/XR) <= M1 (l.133, with I at its upper and XR at its lower end). The midpoint rule remainder bound is as in (iv).
PO-5: ip = sqrt2 I phi(a;E), phi = sin(th+a) - E sin a, E = exp(-th/XR), th = wt >= 0. E is increasing in XR so E in [Elo,Ehi]; phi is linear in E so its extreme over E at fixed a is at an endpoint, and sup over (a,E) = max over the two endpoint functions (l.158-160). For each endpoint function over the a-interval: if phi' = cos(th+a) - E cos a has a certain sign on the a-ball, phi is monotone and the endpoints bound it; otherwise bisect (depth 7); at depth 0 either phi' vanishes at some a* of the piece, then |phi'(a)| <= 2|a - a*| (|phi''| = |-sin(th+a) + E sin a| <= 1 + E <= 2 as E <= 1), so |phi - phi(a0)| <= 2 w^2 for piece width w (l.145-147), or it does not vanish and phi is monotone and the endpoints bound it; the slack only widens. The degenerate-midpoint branch returns the amplitude bound R = sqrt((cos th - E)^2 + sin^2 th) (l.148-150). The product sqrt2 I phi is formed from the four corner products (l.162).
Audit result: re-derived, **correct, unchanged**. Evidence: sampling probe above.

## PO-6. Lipschitz continuity of the decision margins (`lip`, `margin_enclosure`) - retained, norm-based derivation

Let c, c' be two sample vectors and delta = c - c', ||delta||_inf = max_i |delta_i|. Let Nw = 32 (FC_ZP, FC_CW) or 16 (HC_CW). The margin of one window ending at k is `Mag_k(c) - 25` with
Mag_k(c) = (2/(Nw sqrt2)) | sum_{i=0}^{Nw-1} c_{k-Nw+1+i} e^{-j th_i} |, th_i = 2 pi i / 32 (terms with negative index are absent: zero padding).
Reverse triangle inequality: | Mag_k(c) - Mag_k(c') | <= (2/(Nw sqrt2)) | sum_i delta_{k-Nw+1+i} e^{-j th_i} | <= (2/(Nw sqrt2)) Nw ||delta||_inf = sqrt2 ||delta||_inf.
The decision margin is a maximum over a set of windows k; |max_k u_k - max_k v_k| <= max_k |u_k - v_k|, so the Lipschitz constant sqrt2 (w.r.t. the sup norm) is preserved. For Nw = 16 the same computation gives sqrt2 as well (the factor 2/Nw is paired with Nw terms).
PEAK: margin = (max_k |c_k| - sqrt2 25)/sqrt2, and | max|c| - max|c'| | <= ||delta||_inf gives L = 1/sqrt2.
RMS_ZP: the window quantity is sqrt(sum_{i in window} c_i^2 / 32) = ||c_window||_2/sqrt32 with at most 32 entries (zero padding), so by the triangle inequality for the Euclidean norm | ||c_w||_2 - ||c'_w||_2 | <= ||delta_w||_2 <= sqrt32 ||delta||_inf, hence the difference is <= ||delta||_inf: L = 1.
Use in the checker: `margin_enclosure` evaluates the margin at the **centre** c of the ip enclosure box and adds L R with R >= max_k |ip_k - c_k| (computed upward, l.257-261), which is the standard Lipschitz enclosure.
Status: derived here from norm inequalities only; **hand proof, not machine-checked**. Evidence (sanity only): `tests/test_margin_equivalence.py` (checker margin vs the frozen float margin, random sup-norm perturbations, 0 violations). Not covered: the equality of the *definition* of the decision with the frozen implementation is assumption T4 (re-typed definitions, l.230-251), not a theorem.

## PO-7. L2 continuation (`check_l2`)

Setting: a record z (all samples observed) with band e, parameters with |x0| <= rho, kappa <= kappa_hi, ik <= ik_hi, I <= Imax, XR >= XRmin, sample step dt = 1/1920, T = n dt. Claim: for all admissible parameters |ip_k - z_k| <= e + delta at every sample, where delta = ik_hi (1 + 7 (rho + Dsamp)^6) Dsamp, so the margin lies in M(z) +- L (e + delta).

Proof (continuation). Write c = ik kappa, y = ip - ik g, so y' = ip' - c F'(x) y and y'' = ip'' - c (kappa F''(x) y^2 + F'(x) y').
(1) *Bootstrap set* S = { t in [0,T] : |x(s) - x0| <= Dbar for all s in [0,t] }. 0 in S. S is closed by continuity. Define Fp >= 1 + 7(rho + Dbar)^6 (V1) and Fpp >= 42 (rho + Dbar)^5 so that on S, 1 <= F'(x) <= Fp and |F''(x)| <= Fpp (|x| <= |x0| + |x - x0| <= rho + Dbar).
(2) *Bound on y on S.* Between consecutive samples y varies by at most ipd dt + c Fp sup|y| dt (|y'| <= ipd + c Fp |y|, with ipd >= |ip'|). At a sample |y(t_k)| <= Z + e where Z = max|z_k| (the sample hypothesis is the *observation* |y_k - z_k| <= e; **this is why every sample must be observed**). Taking the left anchor sample t_{k-1} of the interval containing t: sup|y| <= Z + e + ipd dt + c Fp dt sup|y|, i.e. sup|y| (1 - c Fp dt) <= Z + e + ipd dt, which is (V2) with den = 1 - c Fp dt > 0 (checked) and Y >= (Z + e + ipd dt)/den.
(3) *Second derivative on S.* |y'| <= ipd + c Fp Y =: Ly, |y''| <= ipp + c (Fpp kappa Y^2 + Fp Ly) <= M2 (V4).
(4) *Displacement at samples.* x - x0 = d, d' = kappa y. By the trapezoid rule over each sample interval, d(t_k) = kappa [ trapz(y)_k + remainder ], |remainder| <= T dt^2 M2/12 (V5 uses M2 as bound of |y''|). Since |y_j - z_j| <= e, the trapezoid sum of y differs from the trapezoid sum of z by at most e T, so |d(t_k)| <= kappa (P + e T + T dt^2 M2/12) where P = max_k |trapz(z)_k| (computed from the record, upward rounded). This bounds d **at the samples**; between samples |d(t) - d(t_k)| <= kappa Y dt. So on S, sup_{[0,T]} |d| <= Dsamp + kappa Y dt (V5 + above).
(5) *Closure.* If Dbar > Dsamp + kappa Y dt (V6, strict), then on S the displacement is strictly smaller than Dbar, so S is open in [0,T] (the strict inequality gives room for continuity) as well as closed and non-empty; [0,T] connected => S = [0,T]. (This is the point that needs strictness: with Dbar = Dsamp the argument would give only |d| <= Dbar and could not exclude the first-touching time, and the test `no_strict_closure` correctly fails.)
(6) *Conclusion.* On [0,T], |d(t_k)| <= Dsamp so |ip_k - z_k| <= |ip_k - y_k| + |y_k - z_k| <= ik F'(x) |d(t_k)| + e <= ik (1 + 7 (rho + Dsamp)^6) Dsamp + e = delta + e. PO-6 then gives the margin enclosure.
**Needed hypotheses (all checked in `check_l2`):** all samples observed (z has no `None`); e, rho, Dbar, Dsamp, Fp, Fpp, Y, M2 >= 0 and finite; kappa_hi, ik_hi, Imax, XRmin > 0; supported decision. Constants are only *candidates* from the untrusted `l2.py`; every inequality V1, V2, V4, V5, V6 is re-evaluated in arb with outward bounds (l.506-514). **Not proved:** non-emptiness of the admissible set (needs a witness); applicability only to light load (heavy load: 9/54 applicable, remaining scenarios return `valid=False`). The argument is a hand proof; **the continuation step (5) is the part that has not been independently reviewed.**
Evidence (not proof): `tests/test_l2_closure.py` (108 scenarios, 63 proposed, 63 valid, 0 wrong, 0 not enclosing truth; 5 tampered records rejected), `tests/test_r4_03_contract_validation.py` (14 malformed L2 records rejected without exception).

## PO-8. Partition (`check_tree`)

Invariant: the leaves are exactly the childless nodes of the declared split tree, every split value lies strictly inside its parent's interval, every split node has both children, and every leaf obtains a box; therefore the leaf boxes partition the root domain (up to shared faces). The checker recomputes this structurally and exactly (floats are exact, comparisons are exact). `split_leaf` of the proposer is irrelevant for trust. Evidence: `tests/test_r3_02_partition.py` (holes, outside-parent split, orphaned children, doubly declared path all give INVALID_RECEIPT).

## PO-9. Verdict logic and fail-closed semantics (`check`, l.392-482)  (R4-02, R4-04)

Stages 0-4 can only terminate with INVALID_RECEIPT (or INDETERMINATE/NO_DECISION_WINDOW after full integrity) and **never** call `analyze` or `check_l2`; static enumeration of all `return` statements of `check` (AST walk in `tests/test_r4_04_precedence.py`) shows seven exits before the first numerical evaluation, each through `invalid(...)` or the NO_DECISION_WINDOW exit that is placed after the digest and coverage stages. There is no `max_leaves` argument (R4-02): `check` iterates over **every** leaf; a leaf claimed `FRONTIER`, a leaf for which `analyze` returns `NO_WINDOW`, and a leaf for which analysis raises are all counted in `unresolved` (l.438, 441, 440) and `tree_pos`/`tree_neg`/`all_excl` require `unresolved == 0` (l.464). A positive verdict additionally requires a validated witness (non-emptiness). Soundness alarms (l.466-472) turn contradictions (a validated witness inside a leaf the checker itself "proved" inadmissible; sign conflicts with an all-leaf certificate) into INVALID_RECEIPT instead of a certificate. `accepted` is true iff the checker's own verdict equals the claim and is not INVALID_RECEIPT (l.481).

## PO-10. Witness inclusion (`Chan`, `analyze(point=True)`)  (R4-01)

For an observed sample with exact band [lo,hi] (rational: `Fraction` of the contract floats; BAND: [z-e, z+e]; ADC code q with LSB L: [(2q-1)L/2, (2q+1)L/2], the closed hull of the round-to-nearest bin, so it is also valid for every tie convention), a point-parameter witness is **included** at sample k iff `lo < Fraction(yl)` and `Fraction(yh) < hi` where [yl,yh] is the arb/outward-float enclosure of y_k (strict inequality, exact comparison). Strict inclusion of an enclosure of the true value implies lo < y_k < hi, hence membership in the open, half-open and closed band. **Exclusion** uses the closed band (`yh < lo` or `yl > hi`), so it is correct for every tie convention. The outward float band `lof/hif` is used only for conservative *tightening* of the ip enclosure (l.294-297) and never for inclusion. A witness must also lie in the declared domain (`inside`). Evidence: `tests/test_r4_01_inclusion.py` (exact boundary and sub-ULP cases; a non-float-representable band edge is accepted by the S0.3 predicate and rejected by S0.4; L-channel float-by-float shrink: S0.4 threshold e = 7.105427357601003e-15 is exactly the largest e for which the enclosure still fits, S0.3 accepted down to 0.625 of it).

---------------------------------------------------------------------------------------------------------------------------------------------

## What this document does NOT establish
1. No obligation has been machine-checked or independently reviewed.
2. The trust base items T1-T4 (`SOUNDNESS_CONTRACT.md`) are assumptions.
3. PO-7 is a hand proof for a restricted (light-load) regime; PO-1/2 are hand proofs for the new `_step`.
4. The proposer kernel is not part of the trusted base and was not re-audited.
5. Nothing here is a statement about real current transformers, field data or the evidence-sufficiency hypothesis beyond the reduced single-valued model.
