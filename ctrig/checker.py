"""checker.py - CT-DSE-01 S0.5 trusted receipt checker (S0.4 + R5-01 observation contract + R5-03 numeric-boundary invariants).

Depends only on the Python standard library (json, hashlib, math, fractions) and python-flint (arb ball arithmetic).  It does NOT import kernel.py, search.py, ctrig.so, numpy or any vendored
S0/S0.1/S0.2/S0.3 code, and it contains its own definitions of the frozen decision mechanisms.  It re-derives every claim of a receipt and issues the verdict itself.

Verdict precedence (R4-04) - a receipt is processed in fixed stages and every stage before the numerics can only END the run with INVALID_RECEIPT:
  stage 0  anchor     optional external SHA-256 anchor of THIS source file (R4-05)
  stage 1  schema     strict structural + physical-domain validation of the contract, tree, leaves, witnesses (R4-03); no numerical evaluation happens before this passes
  stage 2  integrity  frozen-model equality, contract / model / input digests
  stage 3  coverage   exact partition coverage of the declared domain by the leaves (no holes, no overlaps by construction, every leaf has a box)
  stage 4  window     decision-window existence (INDETERMINATE / NO_DECISION_WINDOW, only reachable for an integrity-valid receipt)
  stage 5  numerics   every leaf and every witness is evaluated (there is NO partial-verification mode, R4-02); any leaf that is not proven blocks every positive certificate
Observation contract (R5-01): contract.nobs = index of the LAST sample at which any channel may be observed.  Every channel array has exactly n+1 entries; entries 0..nobs may be None (unobserved) or a value;
EVERY entry with index k > nobs MUST be None.  A declared observation beyond nobs is a schema error (stage 1, before any numerics) - it is never silently ignored.  The decision margin is evaluated over all n+1 samples.
Numeric-boundary invariants (R5-03): every enclosure that feeds a decision (ip enclosure, tightened ip enclosure, margin enclosure, observation band, partition box, witness point) is checked finite and
interval-ordered (lo<=hi) at the boundary; a violation raises InvariantError, the leaf then counts as EXCEPTION (unproven, blocks every positive certificate) and a witness as WIT_FAIL.  +-inf in the
per-sample trajectory enclosures G/Y is the documented 'no information' sentinel: it can never exclude, include or tighten (see Chan.excluded/included and analyze).  A witness outside the declared domain is rejected BEFORE any numerics.
Trust base (docs/SOUNDNESS_CONTRACT.md): (T1) FLINT/arb ball arithmetic is correct; (T2) python float -> arb / Fraction conversions are exact; (T3) the lemmas of docs/PROOF_OBLIGATIONS.md;
(T4) the frozen model/decision definitions below equal the contract's model.
"""
import json,hashlib,math,sys,time,os
from fractions import Fraction
import flint
from flint import arb,ctx
ctx.prec=100
CHECKER_VERSION='S0.5.1-checker-1'     # version identity (a label; NOT a digest and NOT trusted by itself)
def environment():
    """R5-03: exact runtime identity recorded in every checker report (informational; trust comes only from the external source-digest anchor + the documented dependency assumptions)."""
    return dict(python=sys.version.replace('\n',' '),python_flint=getattr(flint,'__version__','?'),flint_c_library=getattr(flint,'__FLINT_VERSION__','?'),arb_precision_bits=ctx.prec,
                arithmetic='arb ball arithmetic (FLINT) at %d bits; python float<->Fraction conversions exact; Fraction exact'%ctx.prec,float_format='IEEE-754 binary64 (hex-float contract values)')
def source_sha256():
    """SHA-256 of the exact bytes of this source file (source integrity).  External trust anchoring = comparing this value with a digest published outside the package (check(...,expect_sha256=...))."""
    with open(os.path.abspath(__file__),'rb') as f: return hashlib.sha256(f.read()).hexdigest()
# ---------------- frozen model constants (re-typed here on purpose; compared with the receipt's contract) ----------------
FROZEN=dict(fs=1920,f0=60,pickup_hex=(25.0).hex(),F='x+x^7',family='ip=sqrt2*I*(sin(wt+a)-sin(a)*exp(-wt/XR))',name='reduced-single-valued-CT',
            lip={'FC_ZP':'sqrt2','FC_CW':'sqrt2','HC_CW':'sqrt2','PEAK':'1/sqrt2','RMS_ZP':'1'})
DIMS=[(0,1),(2,3),(4,5),(6,7),(8,9),(10,11),(12,13)]; DIMNAMES=['I','XR','alpha','x0','kappa','ik','x0b']
DECISIONS=('FC_ZP','FC_CW','HC_CW','PEAK','RMS_ZP')
VERDICTS=('CERTIFIED_TRIP','CERTIFIED_NO_TRIP','DEMONSTRATED_CONFLICT','INDETERMINATE','INCONSISTENT_EVIDENCE','INVALID_RECEIPT')
LEAF_CLAIMS=('EXCL_A','EXCL_B','EXCL_L','EXCL_EMPTY','ALIVE','FRONTIER')
FORMATS=('CTDSE01-S0.3-RECEIPT-1','CTDSE01-S0.4-RECEIPT-1','CTDSE01-S0.5-RECEIPT-1')
CH_IDS=('A','B','L'); MECHS=('BAND','ADC')
LIM=dict(n=4096,sub=1024,leaves=400000,witnesses=64,depth=256,absmax=1e6,adc=2**40)
def canon(o): return json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(o): return hashlib.sha256((o if isinstance(o,str) else canon(o)).encode()).hexdigest()
def hx(s): return None if s is None else float.fromhex(s)
class InvariantError(Exception): pass
def _fo(lo,hi,what):
    """finite + interval-order invariant at a numerical boundary: lo,hi finite floats with lo<=hi, else InvariantError (fail-closed)."""
    if not (isinstance(lo,float) and isinstance(hi,float) and math.isfinite(lo) and math.isfinite(hi) and lo<=hi): raise InvariantError('%s: enclosure not finite/ordered'%what)
    return lo,hi
# ---------------- outward float conversions ----------------
def dn(x):
    """float <= every value of the ball x (outward); -inf when unbounded/NaN/overflowing (conservative)"""
    l=x.lower()
    if not l.is_finite(): return -math.inf
    try: v=float(l.mid())
    except Exception: return -math.inf
    if math.isinf(v): return -math.inf
    v=math.nextafter(v,-math.inf)
    for k in range(80):
        if arb(v)<=x: return v
        v=v-abs(v)*2.0**(-52+k//2) if k>=4 else math.nextafter(v,-math.inf)
    return -math.inf
def up(x):
    """float >= every value of the ball x (outward); +inf when unbounded/NaN/overflowing (conservative)"""
    u=x.upper()
    if not u.is_finite(): return math.inf
    try: v=float(u.mid())
    except Exception: return math.inf
    if math.isinf(v): return math.inf
    v=math.nextafter(v,math.inf)
    for k in range(80):
        if arb(v)>=x: return v
        v=v+abs(v)*2.0**(-52+k//2) if k>=4 else math.nextafter(v,math.inf)
    return math.inf
def fdown(q):
    """largest float <= the exact rational q"""
    f=float(q)
    return math.nextafter(f,-math.inf) if Fraction(f)>q else f
def fup(q):
    """smallest float >= the exact rational q"""
    f=float(q)
    return math.nextafter(f,math.inf) if Fraction(f)<q else f
def ball(lo,hi): return arb(lo) if lo==hi else arb(lo).union(arb(hi))
SQ2=lambda: arb(2).sqrt()
def Fb(x): return x+x**7
def g_range(xl,xh,d):
    """PO-4: range over x0 in [xl,xh] of g(d;x0)=F(x0+d)-F(x0) (F=x+x^7 increasing): extremum at x0=-d/2 equal 2F(d/2) is the MIN for d>=0 and the MAX for d<0; other extremes at endpoints."""
    D=arb(d); vals=[Fb(arb(x)+D)-Fb(arb(x)) for x in ((xl,) if xl==xh else (xl,xh))]
    lo=min(dn(v) for v in vals); hi=max(up(v) for v in vals)
    if xl<=-0.5*d<=xh:
        E=2*Fb(D/2)
        if d>=0: lo=min(lo,dn(E))
        else: hi=max(hi,up(E))
    return lo,hi
_TAB={}
def trig_tab(sub,h):
    key=(sub,h)
    if key not in _TAB:
        a=2*arb.pi()*h/(64*sub); _TAB[key]=(a.sin(),a.cos(),a)
    return _TAB[key]
# ---------------- observation channels: exact rational bands (R4-01) ----------------
def _trajectory_pair(lo,hi,what):
    # R6-01: only the exact loss-of-information sentinel is exempt from finiteness.
    if isinstance(lo,float) and isinstance(hi,float) and lo == -math.inf and hi == math.inf:
        return lo,hi
    return _fo(lo,hi,what)

class Chan:
    """Observation channel.  Each observed sample k carries an EXACT closed rational band [lo_k,hi_k] (python Fractions of the contract's floats):
      BAND : [z-e, z+e]                      (z,e floats; z-e and z+e computed exactly, NOT rounded)
      ADC  : [(2q-1)L/2, (2q+1)L/2]          (integer code q, LSB L float; closed hull of the half-open round-to-nearest bin -> sound for every tie convention)
    EXCLUSION (conservative): y-enclosure [yl,yh] (outward floats) certainly misses the closed band:  yh<lo  or  yl>hi  (exact rational comparison).
    INCLUSION (witness membership): y-enclosure certainly in the OPEN interior:  lo<yl and yh<hi  (exact).  Strict inclusion implies membership in the closed, half-open and open band alike,
    so an outward-rounded band is never used for inclusion."""
    def __init__(s,d,n):
        s.mech=d.get('mech','BAND'); N=n+1
        s.lo=[None]*N; s.hi=[None]*N; s.lof=[None]*N; s.hif=[None]*N
        if s.mech=='BAND':
            e=Fraction(hx(d['e']))
            for k,zs in enumerate(d['z']):
                if zs is None: continue
                z=Fraction(hx(zs)); s.lo[k]=z-e; s.hi[k]=z+e
        else:
            L=Fraction(hx(d['lsb']))
            for k,q in enumerate(d['codes']):
                if q is None: continue
                s.lo[k]=(2*q-1)*L/2; s.hi[k]=(2*q+1)*L/2
        for k in range(N):
            if s.lo[k] is not None:
                if not s.lo[k]<=s.hi[k]: raise InvariantError('observation band %d not ordered'%k)
                s.lof[k]=fdown(s.lo[k]); s.hif[k]=fup(s.hi[k])      # outward float band: used ONLY for conservative tightening, never for inclusion
    def observed(s,k): return k<len(s.lo) and s.lo[k] is not None
    def excluded(s,k,yl,yh):
        _trajectory_pair(yl,yh,'observation exclusion')
        if not s.observed(k): return False
        if math.isfinite(yh) and Fraction(yh)<s.lo[k]: return True
        if math.isfinite(yl) and Fraction(yl)>s.hi[k]: return True
        return False
    def included(s,k,yl,yh):
        _trajectory_pair(yl,yh,'observation inclusion')
        if not s.observed(k): return True
        if not (math.isfinite(yl) and math.isfinite(yh)): return False
        return s.lo[k]<Fraction(yl) and Fraction(yh)<s.hi[k]
class Ctx:
    """per-receipt evaluation context (built only from a schema-validated contract)"""
    def __init__(s,c):
        s.c=c; s.dec=c['decision']; s.n=c['n']; s.nobs=c['nobs']; s.sub=c['numerics']['sub']; s.subw=c['numerics']['sub_witness']
        s.dom=[hx(v) for pair in (c['domain'][k] for k in DIMNAMES) for v in pair]
        s.ch={k:Chan(v,s.n) for k,v in c['channels'].items()}
def prep(ctxo,box,sub):
    """parameter balls and constants for a box (14 floats)"""
    box=[float(v) for v in box]
    I=ball(box[0],box[1]); XR=ball(box[2],box[3]); al=ball(box[4],box[5]); ka=ball(box[8],box[9]); ik=ball(box[10],box[11])
    sa=al.sin(); ca=al.cos(); w=2*arb.pi()*60; D=arb(1)/(1920*sub)
    M1=up(SQ2()*arb(box[1])*w*(1+1/arb(box[2]))); M2=up(SQ2()*arb(box[1])*w*w*(1+1/(arb(box[2])*arb(box[2]))))
    return dict(I=I,XR=XR,al=al,ka=ka,ik=ik,sa=sa,ca=ca,D=D,M1=M1,M2=M2,sub=sub,cache={},abox=(box[4],box[5]),xrbox=(box[2],box[3]),ibox=(box[0],box[1]))
def _phi_range(th,E,a0,a1,depth=7):
    """range over alpha in [a0,a1] (exact floats) of phi(alpha)=sin(th+alpha)-E*sin(alpha), E an arb ball with E<=1 (th>=0).
    phi'(alpha)=cos(th+alpha)-E*cos(alpha).  If phi' is certainly of one sign on the alpha-ball, phi is monotone and the endpoints bound it;
    otherwise bisect; at depth 0, if phi' vanishes at some alpha* of the piece then |phi-phi(alpha*)|<=w^2 (|phi''|<=2) so |phi-phi(a0)|<=2w^2 on the piece (if it does not vanish phi is monotone and the endpoints bound it)."""
    def ph(a): return (th+arb(a)).sin()-E*arb(a).sin()
    v0,v1=ph(a0),ph(a1)
    if a0==a1: return dn(v0),up(v0)
    ab=ball(a0,a1); d=(th+ab).cos()-E*ab.cos()
    if d>0 or d<0:
        return min(dn(v0),dn(v1)),max(up(v0),up(v1))
    if depth==0:
        slack=up(2*(arb(a1)-arb(a0))**2)
        return dn(arb(min(dn(v0),dn(v1)))-slack),up(arb(max(up(v0),up(v1)))+slack)
    m=0.5*(a0+a1)
    if not (a0<m<a1):
        sT=th.sin(); cT=th.cos(); R=up(((cT-E)**2+sT**2).sqrt()); return -R,R
    l1,h1=_phi_range(th,E,a0,m,depth-1); l2,h2=_phi_range(th,E,m,a1,depth-1)
    return min(l1,l2),max(h1,h2)
def ip_ball(P,h):
    """enclosure of i_p at time h*D/2 (h half-steps).  ip=sqrt2*I*f, f=phi(alpha;E) with E=exp(-th/XR) monotone in XR, phi linear in E => extremes at E endpoints (PO-5b)."""
    if h in P['cache']: return P['cache'][h]
    s,co,th=trig_tab(P['sub'],h)
    a0,a1=P['abox']; x0,x1=P['xrbox']
    Elo=(-th/arb(x0)).exp(); Ehi=(-th/arb(x1)).exp()
    l1,h1=_phi_range(th,Elo,a0,a1); l2,h2=_phi_range(th,Ehi,a0,a1)
    f=ball(min(l1,l2),max(h1,h2)) if min(l1,l2)<max(h1,h2) else arb(min(l1,l2))
    fl,fh=dn(f),up(f); Il,Ih=P['ibox']
    cs=[SQ2()*arb(a)*arb(b) for a in (Il,Ih) for b in (fl,fh)]      # explicit interval product (ball product of wide factors is lossy)
    lo=min(dn(c) for c in cs); hi=max(up(c) for c in cs); v=ball(lo,hi) if lo<hi else arb(lo)
    P['cache'][h]=v; return v
def _step(P,xl,xh,a,b,hull,ipm):
    """PO-2/PO-4 one sub-step of the two-trajectory enclosure.  Input: enclosure [a,b] of d=x-x0 at the start of the sub-step (all parameters, all x0 in [xl,xh]).
    Returns (an,bn) enclosing d at the end of the sub-step, or None (no information; fail-closed).
    (1) a-priori region E with strict inclusion  Phi(E) subset int(E)  (Phi(E)=[a+D*min(0,Rl(E)), b+D*max(0,Rh(E))], R(E)=rate range over E): every solution starting in [a,b] stays in E on the sub-step.
    (2) lower scheme: the solution e from d(t0)=a is a LOWER bound by monotone flow; its mean of g is <= (g(a)+g(e1))/2 + Tc (trapezoid with curvature remainder Tc)  =>  e(t1) >= a+D*kappa*(ipm-ik*Gav).
    (3) upper scheme symmetric from b.   Tc=D^2*(G2*Cr^2+G1*Lr)/12 bounds |h''|*D^2/12 for h=g(e(s)):  h''=F''(x)e'^2+F'(x)e'',  |e''|<=kappa_hi*(M1+ik_hi*G1*Cr)=Lr,  Cr>=|e'|."""
    D=P['D']; ka=P['ka']; ik=P['ik']; M1=P['M1']
    mx0=max(abs(xl),abs(xh))
    def rate(el,eh):
        gl=g_range(xl,xh,el)[0]; gh=g_range(xl,xh,eh)[1]
        R=ka*(hull-ik*ball(gl,gh)); return dn(R),up(R)
    Rl,Rh=rate(a,b)
    if not (math.isfinite(Rl) and math.isfinite(Rh)): return None
    pad=1e-12*(1.0+max(abs(a),abs(b)))+1e-15
    ok=False
    for it in range(10):
        lo=dn(arb(a)+D*min(0.0,Rl)); hi=up(arb(b)+D*max(0.0,Rh))
        el=min(a,lo)-pad; eh=max(b,hi)+pad
        if not (math.isfinite(el) and math.isfinite(eh)): return None
        Rl,Rh=rate(el,eh)
        if not (math.isfinite(Rl) and math.isfinite(Rh)): return None
        lo2=dn(arb(a)+D*min(0.0,Rl)); hi2=up(arb(b)+D*max(0.0,Rh))
        if lo2>el and hi2<eh: ok=True; break
        pad*=8.0
    if not ok: return None
    Cr=max(abs(Rl),abs(Rh)); mxE=up(arb(mx0)+arb(max(abs(el),abs(eh))))
    G1=up(1+7*arb(mxE)**6); G2=up(42*arb(mxE)**5); kah=up(ka); ikh=up(ik)
    Lr=up(arb(kah)*(arb(M1)+arb(ikh)*arb(G1)*arb(Cr)))
    Tc=up(D*D*(arb(G2)*arb(Cr)**2+arb(G1)*arb(Lr))/12)
    # lower scheme
    gaa=g_range(xl,xh,a)[1]; d1=up(arb(a)+D*Rh); gab=g_range(xl,xh,d1)[1]
    Gav=up((arb(gaa)+arb(gab))/2+arb(Tc))
    an=dn(arb(a)+D*dn(ka*(ipm-ik*arb(Gav))))
    # upper scheme
    gba=g_range(xl,xh,b)[0]; d0=dn(arb(b)+D*Rl); gbb=g_range(xl,xh,d0)[0]
    Gl=dn((arb(gba)+arb(gbb))/2-arb(Tc))
    bn=up(arb(b)+D*up(ka*(ipm-ik*arb(Gl))))
    if not (math.isfinite(an) and math.isfinite(bn)) or an>bn: return None      # R5-03: non-finite or disordered enclosure of d = no information (fail-closed)
    return an,bn
def run_channel(P,xl,xh,nobs,chan=None):
    """Trajectory enclosure for one CT channel (PO-1..PO-4).  Returns (excl_index or None, [(gl,gh)]*(nobs+1), [(yl,yh)]*(nobs+1)).
    Early exit (exclusion) at the first observed sample whose y-enclosure certainly misses its exact band.  If a sub-step cannot be enclosed, every later sample is (-inf,+inf): no exclusion, no inclusion."""
    sub=P['sub']; D=P['D']; ik=P['ik']
    Rr=up(P['M2']*D*D/24); Sh=up(P['M1']*D/2); a=0.0; b=0.0; G=[]; Y=[]; lost=False
    for j in range(nobs+1):
        if j>0 and not lost:
            for s in range(sub):
                st=(j-1)*sub+s; m=ip_ball(P,2*st+1); hull=m+arb(0,Sh); ipm=m+arb(0,Rr)
                r=_step(P,xl,xh,a,b,hull,ipm)
                if r is None: lost=True; break
                a,b=r
        if lost:
            G.append((-math.inf,math.inf)); Y.append((-math.inf,math.inf)); continue
        gl=g_range(xl,xh,a)[0]; gh=g_range(xl,xh,b)[1]; _fo(gl,gh,'trajectory G'); G.append((gl,gh))
        yb=ip_ball(P,2*j*sub)-ik*ball(gl,gh); yl,yh=dn(yb),up(yb); _fo(yl,yh,'trajectory Y'); Y.append((yl,yh))
        if chan is not None and chan.excluded(j,yl,yh): return j,G,Y
    return None,G,Y
# ---------------- decision margins (independent re-implementation of the frozen mechanisms) ----------------
_CS={}
def _cs(i):
    if i not in _CS: a=2*arb.pi()*i/32; _CS[i]=(a.cos(),a.sin())
    return _CS[i]
def margin_of_centre(dec,c,n):
    """rigorous enclosure (lo,hi) floats of M(c) for the float vector c (length n+1); None if no admissible decision instant"""
    pick=arb(25)
    if dec in('FC_ZP','FC_CW','HC_CW'):
        Nw=16 if dec=='HC_CW' else 32; k0={'FC_ZP':0,'FC_CW':31,'HC_CW':15}[dec]
        if n+1<(k0+1): return None
        lo=-1e300; hi=-1e300
        for k in range(k0,n+1):
            re=arb(0); im=arb(0)
            for i in range(Nw):
                idx=k-(Nw-1)+i
                if idx<0: continue
                co,si=_cs(i); v=arb(c[idx]); re+=v*co; im-=v*si
            q=re**2+im**2; ql=max(0.0,dn(q)); qh=max(0.0,up(q)); mg_l=dn(arb(ql).sqrt()*2/Nw/SQ2()-pick); mg_h=up(arb(qh).sqrt()*2/Nw/SQ2()-pick)
            lo=max(lo,mg_l); hi=max(hi,mg_h)
        return lo,hi
    if dec=='PEAK':
        mxa=max(abs(v) for v in c); m=(arb(mxa)-SQ2()*pick)/SQ2(); return dn(m),up(m)
    if dec=='RMS_ZP':
        lo=-1e300; hi=-1e300
        for k in range(n+1):
            ssum=arb(0)
            for i in range(max(0,k-31),k+1): ssum+=arb(c[i])**2
            r=(ssum/32); rl=max(0.0,dn(r)); rh=max(0.0,up(r)); lo=max(lo,dn(arb(rl).sqrt()-pick)); hi=max(hi,up(arb(rh).sqrt()-pick))
        return lo,hi
    raise ValueError(dec)
def lip(dec):
    return {'FC_ZP':SQ2(),'FC_CW':SQ2(),'HC_CW':SQ2(),'PEAK':1/SQ2(),'RMS_ZP':arb(1)}[dec]
def margin_enclosure(dec,n,lo,hi):
    """margin range over every i_p vector with lo<=ip<=hi (sup-norm Lipschitz argument PO-6): M(c) +- L*R with R>=max_k|ip_k-c_k| (upward-rounded)"""
    c=[0.5*(l+h) for l,h in zip(lo,hi)]; R=0.0
    for l,h,cc in zip(lo,hi,c): R=max(R,up(arb(h)-arb(cc)),up(arb(cc)-arb(l)))
    m=margin_of_centre(dec,c,n)
    if m is None: return None
    LR=lip(dec)*arb(R); return dn(arb(m[0])-LR),up(arb(m[1])+LR)
# ---------------- leaf / witness analysis ----------------
def analyze(C,box,sub,hint=None,point=False):
    """Prove exclusion or compute the margin enclosure of box.  Returns dict(status, k, mlo, mhi).  point=True: witness-membership test for a degenerate box (strict INCLUSION in every observed band)."""
    P=prep(C,box,sub); n=C.n; nobs=C.nobs; ch=C.ch
    ipl=[]; iph=[]
    for k in range(n+1):
        v=ip_ball(P,2*k*sub); lo_,hi_=_fo(dn(v),up(v),'ip enclosure k=%d'%k); ipl.append(lo_); iph.append(hi_)
    if 'L' in ch and not point:
        for k in range(nobs+1):
            if ch['L'].excluded(k,ipl[k],iph[k]): return dict(status='EXCL_L',k=k)
    GA=GB=YA=YB=None
    if 'A' in ch:
        ex,GA,YA=run_channel(P,box[6],box[7],nobs,None if point else ch['A'])
        if ex is not None: return dict(status='EXCL_A',k=ex)
    if 'B' in ch:
        ex,GB,YB=run_channel(P,box[12],box[13],nobs,None if point else ch['B'])
        if ex is not None: return dict(status='EXCL_B',k=ex)
    if point:   # inclusion tests: y-enclosure STRICTLY inside the exact band for every observed sample; ip-enclosure strictly inside the L band
        ok=True
        for name,Y in (('A',YA),('B',YB)):
            if name in ch:
                for k in range(nobs+1):
                    if not ch[name].included(k,Y[k][0],Y[k][1]): ok=False
        if 'L' in ch:
            for k in range(nobs+1):
                if not ch['L'].included(k,ipl[k],iph[k]): ok=False
        m=margin_enclosure(C.dec,n,ipl,iph)
        if m is not None: _fo(m[0],m[1],'witness margin enclosure')
        return dict(status='WIT_OK' if ok else 'WIT_FAIL',mlo=None if m is None else m[0],mhi=None if m is None else m[1])
    # tighten ip at observed samples (valid for admissible parameters; the outward float band only widens, so this is conservative)
    lo=list(ipl); hi=list(iph)
    for k in range(nobs+1):
        if 'L' in ch and ch['L'].observed(k):
            lo[k]=max(lo[k],ch['L'].lof[k]); hi[k]=min(hi[k],ch['L'].hif[k])
        for name,G in (('A',GA),('B',GB)):
            if name in ch and G is not None and ch[name].observed(k):
                gl,gh=_trajectory_pair(*G[k],'trajectory tightening')
                if math.isfinite(gl) and math.isfinite(gh):
                    bd=ball(ch[name].lof[k],ch[name].hif[k])+P['ik']*ball(gl,gh); lo[k]=max(lo[k],dn(bd)); hi[k]=min(hi[k],up(bd))
        if lo[k]>hi[k]: return dict(status='EXCL_EMPTY',k=k)     # certain emptiness of the tightened enclosure (an exact decision, not an invariant violation)
        _fo(lo[k],hi[k],'tightened ip enclosure k=%d'%k)
    m=margin_enclosure(C.dec,n,lo,hi)
    if m is None: return dict(status='NO_WINDOW')
    _fo(m[0],m[1],'margin enclosure')
    return dict(status='ALIVE',mlo=m[0],mhi=m[1])
# ---------------- partition coverage ----------------
def check_tree(root,splits,leaves):
    """exact coverage proof: boxes are float-exact; every split value strictly inside its parent's interval; leaves = exactly the childless nodes; every leaf obtains a box"""
    errs=[]; boxes={'':list(root)}
    paths=sorted(set(splits)|set(leaves),key=lambda p:(len(p),p))
    if set(splits)&set(leaves): errs.append('path both split and leaf')
    if '' not in splits and '' not in leaves: errs.append('missing root')
    for p in paths:
        if p=='' : continue
        par=p[:-1]
        if par not in splits: errs.append('parent of %r is not a split'%p); continue
        if p not in boxes:
            if par not in boxes: errs.append('parent box missing for %r'%p); continue
            d,v=splits[par]; d=int(d); v=hx(v) if isinstance(v,str) else v; bx=list(boxes[par]); a,b=DIMS[d]
            if not (bx[a]<v<bx[b]): errs.append('split value of %r not strictly inside'%par); continue
            if p[-1]=='0': bx[b]=v
            elif p[-1]=='1': bx[a]=v
            else: errs.append('bad path char'); continue
            boxes[p]=bx
    for p in splits:
        for ch in (p+'0',p+'1'):
            if ch not in splits and ch not in leaves: errs.append('child %r of split %r missing (hole in the partition)'%(ch,p))
    for p in leaves:
        if p not in boxes: errs.append('leaf %r has no box (unreachable or malformed partition)'%p)
    for p,bx in boxes.items():
        for a,b in DIMS:
            if not (math.isfinite(bx[a]) and math.isfinite(bx[b]) and bx[a]<=bx[b]): errs.append('box of %r is not finite/ordered'%p); break
    return errs,boxes
# ---------------- strict schema + physical-domain validation (R4-03) ----------------
class SE(Exception): pass
def _need(c,m):
    if not c: raise SE(m)
def _isint(v,lo,hi): return isinstance(v,int) and not isinstance(v,bool) and lo<=v<=hi
def _hexf(v,what,allow_none=False):
    if v is None and allow_none: return None
    _need(isinstance(v,str) and 0<len(v)<=48,what+': not a hex-float string')
    try: f=float.fromhex(v)
    except Exception: raise SE(what+': unparsable hex float')
    _need(math.isfinite(f),what+': non-finite value'); return f
def _chan(name,d,n,nobs):
    _need(isinstance(d,dict),'channel %s: not an object'%name)
    mech=d.get('mech','BAND'); _need(mech in MECHS,'channel %s: unsupported mechanism %r'%(name,mech))
    if mech=='BAND':
        _need(set(d)<={'mech','z','e'} and 'z' in d and 'e' in d,'channel %s: BAND needs exactly z,e'%name)
        z=d['z']; _need(isinstance(z,list) and len(z)==n+1,'channel %s: z length != n+1'%name)
        for i,v in enumerate(z):
            _hexf(v,'channel %s z[%d]'%(name,i),allow_none=True)
            _need(i<=nobs or v is None,'channel %s: observation declared at index %d > nobs=%d (observation contract: every entry after nobs must be null)'%(name,i,nobs))
        e=_hexf(d['e'],'channel %s e'%name); _need(e>=0,'channel %s: negative uncertainty'%name); _need(e<=LIM['absmax'],'channel %s: e too large'%name)
    else:
        _need(set(d)=={'mech','lsb','codes'},'channel %s: ADC needs exactly mech,lsb,codes'%name)
        L=_hexf(d['lsb'],'channel %s lsb'%name); _need(0<L<=LIM['absmax'],'channel %s: lsb must be positive'%name)
        q=d['codes']; _need(isinstance(q,list) and len(q)==n+1,'channel %s: codes length != n+1'%name)
        for i,v in enumerate(q):
            _need(v is None or _isint(v,-LIM['adc'],LIM['adc']),'channel %s codes[%d]: not an integer code'%(name,i))
            _need(i<=nobs or v is None,'channel %s: observation declared at index %d > nobs=%d (observation contract: every entry after nobs must be null)'%(name,i,nobs))
def _witness(w,what):
    _need(isinstance(w,dict) and 'theta' in w,what+': malformed witness')
    th=w['theta']; _need(isinstance(th,list) and len(th)==7,what+': theta must have 7 entries')
    for i,v in enumerate(th): _hexf(v,what+' theta[%d]'%i)
    if 'sub' in w: _need(_isint(w['sub'],1,LIM['sub']),what+': bad sub')
def validate(rec):
    """Raise SE on the first violation.  No numerical evaluation (no arb, no trajectory) happens here."""
    _need(isinstance(rec,dict),'receipt is not an object')
    _need(rec.get('format') in FORMATS,'unsupported receipt format')
    for k in ('contract','digests','tree','leaves','verdict_claim'): _need(k in rec,'missing field '+k)
    _need(rec['verdict_claim'] in VERDICTS,'unsupported verdict_claim')
    c=rec['contract']; _need(isinstance(c,dict),'contract is not an object')
    _need(set(c)=={'model','decision','n','nobs','domain','channels','numerics'},'contract keys differ from the supported schema')
    _need(isinstance(c['model'],dict),'model is not an object')
    _need(c['decision'] in DECISIONS,'unsupported decision mechanism %r'%(c['decision'],))
    n=c['n']; _need(_isint(n,1,LIM['n']),'n must be an integer in 1..%d'%LIM['n']); _need(_isint(c['nobs'],0,n),'nobs must be an integer in 0..n')
    nu=c['numerics']; _need(isinstance(nu,dict) and set(nu)=={'sub','sub_witness'},'numerics keys'); _need(_isint(nu['sub'],1,LIM['sub']) and _isint(nu['sub_witness'],1,LIM['sub']),'integration subdivisions must be positive integers')
    dom=c['domain']; _need(isinstance(dom,dict) and set(dom)==set(DIMNAMES),'domain must have exactly the keys %s'%DIMNAMES)
    d={}
    for k in DIMNAMES:
        v=dom[k]; _need(isinstance(v,list) and len(v)==2,'domain %s: not an interval [lo,hi]'%k)
        lo=_hexf(v[0],'domain %s lo'%k); hi=_hexf(v[1],'domain %s hi'%k); _need(lo<=hi,'domain %s: reversed interval'%k); _need(max(abs(lo),abs(hi))<=LIM['absmax'],'domain %s: out of range'%k); d[k]=(lo,hi)
    for k in ('I','XR','kappa','ik'): _need(d[k][0]>0,'domain %s: physical parameter must be strictly positive'%k)
    _need(d['alpha'][1]-d['alpha'][0]<=4*math.pi+1e-9,'domain alpha: width exceeds 2 periods')
    _need(isinstance(c['channels'],dict),'channels is not an object')
    for k,v in c['channels'].items():
        _need(k in CH_IDS,'unsupported channel identifier %r'%(k,)); _chan(k,v,n,c['nobs'])
    dg=rec['digests']; _need(isinstance(dg,dict),'digests is not an object')
    for k in ('contract','model_spec','inputs'): _need(isinstance(dg.get(k),str) and len(dg[k])==64,'digest %s missing or malformed'%k)
    t=rec['tree']; _need(isinstance(t,dict) and isinstance(t.get('splits'),dict),'tree.splits missing'); lv=rec['leaves']; _need(isinstance(lv,dict) and len(lv)>=1,'leaves missing')
    _need(len(lv)<=LIM['leaves'] and len(t['splits'])<=LIM['leaves'],'tree too large')
    for p,sv in t['splits'].items():
        _need(isinstance(p,str) and len(p)<=LIM['depth'] and set(p)<={'0','1'},'split path malformed'); _need(isinstance(sv,list) and len(sv)==2 and _isint(sv[0],0,6),'split dimension must be an integer 0..6'); _hexf(sv[1],'split value')
    for p,cl in lv.items():
        _need(isinstance(p,str) and len(p)<=LIM['depth'] and set(p)<={'0','1'},'leaf path malformed'); _need(isinstance(cl,dict) and cl.get('claim') in LEAF_CLAIMS,'unsupported leaf claim')
    ws=rec.get('witnesses',[]); _need(isinstance(ws,list) and len(ws)<=LIM['witnesses'],'witnesses malformed')
    for i,w in enumerate(ws): _witness(w,'witness %d'%i)
def validate_bank(bank):
    _need(isinstance(bank,list) and len(bank)<=LIM['witnesses'],'witness bank malformed')
    for i,w in enumerate(bank): _witness(w,'bank witness %d'%i)
# ---------------- main check ----------------
def check(rec,witness_bank=None,expect_sha256=None,verbose=False):
    """Fixed-stage verification (see module docstring).  There is NO partial-verification mode: every leaf and every witness is evaluated, and any leaf that is not proven blocks every positive certificate."""
    t0=time.time(); src=source_sha256(); claim=rec.get('verdict_claim') if isinstance(rec,dict) else None
    anchored=(expect_sha256 is not None and str(expect_sha256).strip().lower()==src)
    rep=dict(checker_version=CHECKER_VERSION,checker_source_sha256=src,anchor=dict(expected=expect_sha256,anchored=anchored,note='anchored=True only if the running source equals a digest supplied from OUTSIDE this package'),
             flint_version=getattr(flint,'__version__','?'),python=sys.version.split()[0],environment=environment(),errors=[],warnings=[],stages={})
    def invalid(stage,msgs):
        rep['stages'][stage]='FAIL'; rep['errors']+=list(msgs); rep['verdict']='INVALID_RECEIPT'; rep['accepted']=False; rep['claim_matches_verdict']=(claim=='INVALID_RECEIPT'); rep['seconds']=round(time.time()-t0,2); return rep
    # stage 0: external anchor
    if expect_sha256 is not None and not anchored: return invalid('anchor',['running checker source SHA-256 %s differs from the external anchor'%src])
    rep['stages']['anchor']='ok' if anchored else 'unanchored'
    # stage 1: schema + physical domain (no numerics)
    try:
        validate(rec)
        if witness_bank: validate_bank(witness_bank)
    except SE as ex: return invalid('schema',['schema: %s'%ex])
    except Exception as ex: return invalid('schema',['schema: malformed receipt (%s)'%type(ex).__name__])
    rep['stages']['schema']='ok'; c=rec['contract']
    # stage 2: frozen model + digests
    errs=[]; m=c['model']
    if not (m.get('fs')==FROZEN['fs'] and m.get('f0')==FROZEN['f0'] and m.get('pickup')==FROZEN['pickup_hex'] and m.get('F')==FROZEN['F'] and m.get('family')==FROZEN['family'] and m.get('name')==FROZEN['name'] and set(m)=={'fs','f0','pickup','F','family','name'}):
        errs.append('model differs from frozen model')
    try:
        if rec['digests']['contract']!=sha(c): errs.append('contract digest mismatch')
        if rec['digests']['model_spec']!=sha(m): errs.append('model digest mismatch')
        if rec['digests']['inputs']!=sha(c['channels']): errs.append('input digest mismatch')
    except Exception as ex: errs.append('digest computation failed (%s)'%type(ex).__name__)
    rep['digests_claimed_checker']=rec['digests'].get('checker'); rep['claimed_checker_equals_running_source']=(rec['digests'].get('checker')==src)    # informational only: never used for trust
    if errs: return invalid('digests',errs)
    rep['stages']['digests']='ok'
    # stage 3: partition coverage
    try:
        C=Ctx(c); cov,boxes=check_tree(C.dom,rec['tree']['splits'],rec['leaves'])
    except Exception as ex: return invalid('coverage',['coverage: %s'%type(ex).__name__])
    rep['coverage_errors']=cov
    if cov: return invalid('coverage',cov)
    rep['stages']['coverage']='ok'; n=C.n
    # stage 4: decision window (only reachable for an integrity-valid receipt)
    if (C.dec=='FC_CW' and n<31) or (C.dec=='HC_CW' and n<15):
        rep['stages']['window']='none'; rep['verdict']='INDETERMINATE'; rep['reason']='NO_DECISION_WINDOW'; rep['accepted']=(claim=='INDETERMINATE'); rep['claim_matches_verdict']=rep['accepted']; rep['seconds']=round(time.time()-t0,2); return rep
    rep['stages']['window']='ok'
    # stage 5: numerics - EVERY leaf is evaluated
    stats=dict(EXCL_A=0,EXCL_L=0,EXCL_B=0,EXCL_EMPTY=0,ALIVE=0,FRONTIER=0,UNRESOLVED=0,EXCEPTION=0,claims_rejected=0,claims_conservative=0)
    alive=[]; allmlo=[]; allmhi=[]; lv=sorted(rec['leaves'].items()); lstat={}
    for p,cl in lv:
        claim_l=cl['claim']
        if claim_l=='FRONTIER': stats['FRONTIER']+=1; lstat[p]='FRONTIER'; continue
        try: r=analyze(C,boxes[p],C.sub,hint=cl.get('k'))
        except Exception as ex: stats['EXCEPTION']+=1; lstat[p]='EXCEPTION'; rep['warnings'].append('leaf %r: %s'%(p,type(ex).__name__)); continue
        if r['status']=='NO_WINDOW': stats['UNRESOLVED']+=1; lstat[p]='UNRESOLVED'; continue
        lstat[p]=r['status']
        if r['status'].startswith('EXCL'):
            stats[r['status']]+=1
            if claim_l=='ALIVE': stats['claims_conservative']+=1
        else:
            stats['ALIVE']+=1; alive.append((p,r)); allmlo.append(r['mlo']); allmhi.append(r['mhi'])
            if claim_l.startswith('EXCL'): stats['claims_rejected']+=1
    nex=stats['EXCL_A']+stats['EXCL_L']+stats['EXCL_B']+stats['EXCL_EMPTY']
    unresolved=stats['FRONTIER']+stats['UNRESOLVED']+stats['EXCEPTION']
    if nex+stats['ALIVE']+unresolved!=len(lv): return invalid('numerics',['internal accounting error: leaves not all accounted for'])
    rep['leaf_stats']=stats; rep['n_leaves']=len(lv); rep['n_leaves_unproven']=unresolved
    rep['alive_margin_range']=[min(allmlo),max(allmhi)] if alive else None      # reporting only: rigorous enclosure of the decision margin over the union of the ALIVE leaves (global only if n_leaves_unproven == 0)
    # witnesses (point admissibility proofs, independent of the tree)
    wit=[]; bank=witness_bank or []
    for w in list(rec.get('witnesses',[]))+list(bank):
        th=[hx(x) for x in w['theta']]; box=[]
        for v in th: box+=[v,v]
        inside=all(C.dom[2*i]<=th[i]<=C.dom[2*i+1] for i in range(7))
        if not inside: r=dict(status='WIT_OUTSIDE',mlo=None,mhi=None)          # R5-03: a point outside the declared domain is rejected BEFORE any numerical evaluation
        else:
            try: r=analyze(C,box,w.get('sub',C.subw),point=True)
            except Exception as ex: r=dict(status='WIT_FAIL',mlo=None,mhi=None); rep['warnings'].append('witness: %s'%type(ex).__name__)
        wit.append(dict(theta=w['theta'],tag=w.get('tag'),inside=inside,ok=(r['status']=='WIT_OK' and inside),mlo=r.get('mlo'),mhi=r.get('mhi'),bank=any(w is b for b in bank)))
    rep['witnesses']=wit; good=[w for w in wit if w['ok'] and w['mlo'] is not None]; rep['n_witnesses_validated']=len(good)
    pos=[w for w in good if w['mlo']>=0]; neg=[w for w in good if w['mhi']<0]
    tree_pos=(unresolved==0 and bool(alive) and all(mm>=0 for mm in allmlo)); tree_neg=(unresolved==0 and bool(alive) and all(mm<0 for mm in allmhi)); all_excl=(unresolved==0 and not alive and nex==len(lv))
    # internal consistency (soundness alarms): a validated admissible witness must never lie in a leaf proven inadmissible, nor contradict an all-leaf sign claim
    alarms=[]
    for w in good:
        th=[hx(x) for x in w['theta']]
        for p,bx in boxes.items():
            if p in rec['leaves'] and lstat.get(p,'').startswith('EXCL') and all(bx[2*i]<=th[i]<=bx[2*i+1] for i in range(7)): alarms.append('validated witness lies in leaf %r proven inadmissible'%p); break
    if tree_pos and neg: alarms.append('all leaves certify TRIP but a validated admissible witness has margin<0')
    if tree_neg and pos: alarms.append('all leaves certify NO_TRIP but a validated admissible witness has margin>=0')
    if alarms: rep['errors']+=alarms; rep['stages']['numerics']='ALARM'; v='INVALID_RECEIPT'
    else:
        rep['stages']['numerics']='ok'
        if pos and neg: v='DEMONSTRATED_CONFLICT'
        elif all_excl: v='INCONSISTENT_EVIDENCE'
        elif tree_pos and pos: v='CERTIFIED_TRIP'
        elif tree_neg and neg: v='CERTIFIED_NO_TRIP'
        else: v='INDETERMINATE'
    rep['verdict']=v; rep['claim_matches_verdict']=(v==claim); rep['accepted']=(v==claim and v!='INVALID_RECEIPT'); rep['seconds']=round(time.time()-t0,2)
    return rep
# ---------------- L2 certificate verification (PO-7) ----------------
def check_l2(rec):
    """rec: dict(kind='L2',dec,z[hex],e,rho,kappa_hi,ik_hi,Imax,XRmin,Dbar,Fp,Fpp,Y,M2,Dsamp) -> dict(valid, sign, margin_lo, margin_hi, delta, failures).
    Strict validation precedes every evaluation: all fields finite; e,rho,Dbar,Dsamp,Fp,Fpp,Y,M2>=0; kappa_hi,ik_hi,Imax,XRmin>0; decision supported; all samples observed (no None)."""
    try:
        _need(isinstance(rec,dict) and rec.get('dec') in DECISIONS,'unsupported decision')
        zl=rec['z']; _need(isinstance(zl,list) and 2<=len(zl)<=LIM['n']+1,'bad record length')
        z=[_hexf(v,'z[%d]'%i) for i,v in enumerate(zl)]          # None / nan / inf rejected: L2 needs every sample
        f={k:_hexf(rec[k],k) for k in ('e','rho','kappa_hi','ik_hi','Imax','XRmin','Dbar','Fp','Fpp','Y','M2','Dsamp')}
        for k in ('e','rho','Dbar','Fp','Fpp','Y','M2','Dsamp'): _need(f[k]>=0,'%s must be >= 0'%k)
        for k in ('kappa_hi','ik_hi','Imax','XRmin'): _need(f[k]>0,'%s must be > 0'%k)
    except SE as ex: return dict(valid=False,failures=['schema: %s'%ex])
    except Exception as ex: return dict(valid=False,failures=['schema: malformed record (%s)'%type(ex).__name__])
    e=arb(f['e']); rho=arb(f['rho']); ka=arb(f['kappa_hi']); ik=arb(f['ik_hi']); Im=arb(f['Imax']); XRm=arb(f['XRmin'])
    Dbar=arb(f['Dbar']); Fp=arb(f['Fp']); Fpp=arb(f['Fpp']); Y=arb(f['Y']); M2=arb(f['M2']); Dsamp=arb(f['Dsamp'])
    n=len(z)-1; dt=arb(1)/1920; T=n*dt; w=2*arb.pi()*60; fails=[]
    ipd=SQ2()*Im*w*(1+1/XRm); ipp=SQ2()*Im*w*w*(1+1/(XRm*XRm)); Z=arb(max(abs(v) for v in z)); c=ik*ka
    tr=arb(0); cum=[arb(0)]
    for k in range(1,n+1):
        tr=tr+(arb(z[k])+arb(z[k-1]))*dt/2; cum.append(tr)
    Pu=max(up(abs(x)) for x in cum)
    def ge(a_,b_): return dn(a_-b_)>=0       # certainly a_>=b_
    def gt(a_,b_): return dn(a_-b_)>0
    if not ge(Fp,1+7*(rho+Dbar)**6): fails.append('V1 Fp')
    if not ge(Fpp,42*(rho+Dbar)**5): fails.append('V1 Fpp')
    den=1-c*Fp*dt
    if not gt(den,0): fails.append('V2 den<=0')
    elif not ge(Y*den,Z+e+ipd*dt): fails.append('V2 Y')
    Ly=ipd+c*Fp*Y
    if not ge(M2,ipp+c*(Fpp*ka*Y*Y+Fp*Ly)): fails.append('V4 M2')
    if not ge(Dsamp,ka*(arb(Pu)+e*T+T*dt*dt*M2/12)): fails.append('V5 Dsamp')
    if not gt(Dbar,Dsamp+ka*Y*dt): fails.append('V6 strict closure Dbar > Dsamp+kappa*Y*dt')
    if fails: return dict(valid=False,failures=fails)
    delta=ik*(1+7*(rho+Dsamp)**6)*Dsamp
    m=margin_of_centre(rec['dec'],z,n)
    if m is None: return dict(valid=False,failures=['no decision window'])
    r=lip(rec['dec'])*(e+delta); mlo=dn(arb(m[0])-r); mhi=up(arb(m[1])+r)
    try: _fo(mlo,mhi,'L2 margin enclosure')
    except InvariantError as ex: return dict(valid=False,failures=['invariant: %s'%ex])
    sign='TRIP' if mlo>=0 else ('NO_TRIP' if mhi<0 else None)
    # R5-03: L2 is a CONDITIONAL margin-sign statement ('every state satisfying the L2 conditions has this sign').  It never establishes that such a state exists, so it is NOT a decision
    # certificate: no CERTIFIED_* verdict is derived from it anywhere in this module (verdicts come only from check()).
    return dict(valid=True,failures=[],sign=sign,margin_lo=mlo,margin_hi=mhi,delta=up(delta),scope='L2_CONDITIONAL_SIGN_ONLY',nonemptiness_established=False,decision_certificate=False)
def main(argv):
    import argparse
    ap=argparse.ArgumentParser(description='CT-DSE-01 S0.5 trusted receipt checker'); ap.add_argument('receipt',nargs='?'); ap.add_argument('--expect-sha256',default=os.environ.get('CTDSE_CHECKER_SHA256'),help='external anchor: SHA-256 of this checker.py published outside the package')
    ap.add_argument('--require-anchor',action='store_true',help='exit non-zero unless the checker source equals --expect-sha256'); ap.add_argument('--identity',action='store_true',help='print version identity + source digest and exit')
    a=ap.parse_args(argv[1:])
    if a.identity: print(json.dumps(dict(checker_version=CHECKER_VERSION,checker_source_sha256=source_sha256(),flint=getattr(flint,'__version__','?'),python=sys.version.split()[0]),indent=1)); return 0
    if not a.receipt: ap.error('receipt path required')
    if a.require_anchor and not a.expect_sha256: print('--require-anchor needs --expect-sha256 (or CTDSE_CHECKER_SHA256)',file=sys.stderr); return 2
    rec=json.load(open(a.receipt)); rep=check(rec,expect_sha256=a.expect_sha256); print(json.dumps(rep,indent=1,default=str))      # S0.5: the full report INCLUDING the witness enclosures
    if a.require_anchor and not rep['anchor']['anchored']: return 2
    return 0 if rep.get('accepted') else 1
if __name__=='__main__': sys.exit(main(sys.argv))
