"""Three narrow non-vacuity controls on the patched checker."""
import copy, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'ctrig'))
import checker
ANCHOR='4c1417a170ec9e3c508b47203e500f993aedbb6c839ae1865b5a62676157ff8f'
source=json.loads((ROOT/'demo/case3_nonunique_states_one_decision/receipt.json').read_text())
rows=[]
for case,want in [('no_witness','INDETERMINATE'),('missing_leaf','INVALID_RECEIPT'),('wrong_claim','CERTIFIED_TRIP')]:
    r=copy.deepcopy(source)
    if case=='no_witness': r['witnesses']=[]
    elif case=='missing_leaf': del r['leaves'][sorted(r['leaves'])[0]]
    else: r['verdict_claim']='CERTIFIED_NO_TRIP'
    rep=checker.check(r,expect_sha256=ANCHOR)
    assert rep['verdict']==want and not rep['accepted'] and rep['anchor']['anchored'],(case,rep)
    rows.append(dict(case=case,verdict=rep['verdict'],accepted=rep['accepted'],anchor=rep['anchor']))
print(json.dumps({'pass':True,'cases':rows},indent=2))
