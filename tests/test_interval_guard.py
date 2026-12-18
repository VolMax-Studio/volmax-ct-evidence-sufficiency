"""R6-01 targeted fail-closed controls, no simulation/search."""
import sys, json, math
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'ctrig'))
import checker as c
cases=[]
for name, ch in [('BAND',c.Chan({'z':[0.0.hex()],'e':0.1.hex()},0)),('ADC',c.Chan({'mech':'ADC','codes':[0],'lsb':0.1.hex()},0))]:
    for operation in ('included','excluded'):
        method=getattr(ch,operation)
        for label,pair in [('reversed',(1.,-1.)),('nan',(math.nan,1.)),('half_inf',(-math.inf,0.)),('inf_same',(math.inf,math.inf)),('int',(0,1))]:
            try: method(0,*pair)
            except c.InvariantError: pass
            else: raise AssertionError((name,operation,label))
            cases.append([name,operation,label,'rejected'])
        assert not method(0,-math.inf,math.inf)
        cases.append([name,operation,'sentinel','no inference'])
    assert ch.included(0,-0.01,0.01)
    assert ch.excluded(0,1.,2.)
    assert not ch.excluded(0,-0.01,0.01)
    assert not ch.included(0,1.,2.)
    cases.append([name,'normal finite controls','PASS'])
r=json.loads((ROOT/'demo/case1_certified_trip/receipt.json').read_text())
ctx=c.Ctx(r['contract'])
box=ctx.dom
P=c.prep(ctx,box,ctx.sub)
with patch.object(c,'g_range',return_value=(1.,-1.)):
    try: c.run_channel(P,box[6],box[7],0)
    except c.InvariantError: cases.append(['trajectory G','reversed','rejected'])
    else: raise AssertionError('malformed G reached consumer')
with patch.object(c,'g_range',return_value=(0.,0.)), patch.object(c,'dn',return_value=1.), patch.object(c,'up',return_value=-1.):
    try: c.run_channel(P,box[6],box[7],0)
    except c.InvariantError: cases.append(['trajectory Y','reversed','rejected'])
    else: raise AssertionError('malformed Y reached consumer')
# End-to-end malformed trajectory: no leaf certificate and no admissible witness.
with patch.object(c,'g_range',return_value=(1.,-1.)):
    result=c.check(r,expect_sha256=c.source_sha256())
assert result['verdict']=='INDETERMINATE' and not result['accepted']
assert result['leaf_stats']['EXCEPTION']>0 and result['n_witnesses_validated']==0
cases.append(['end-to-end malformed G',result['verdict'],'no certificate'])
print(json.dumps({'pass':True,'cases':cases,'count':len(cases),'fault_report':result},indent=2))
