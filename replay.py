"""Replay byte-identical S0.5 receipts; no proposer, GNN, or search."""
import sys, json, hashlib, argparse
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'ctrig'))
import checker
def run(item):
    row, anchor = item
    f=ROOT/'demo'/row['case']/'receipt.json'
    data=f.read_bytes()
    assert hashlib.sha256(data).hexdigest()==row['receipt_sha256']
    r=checker.check(json.loads(data),expect_sha256=anchor)
    assert r['verdict']==row['expected'] and r['accepted'] and r['anchor']['anchored'],(row,r)
    return row['case'],r
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--expect-sha256',required=True)
    p.add_argument('--jobs',type=int,default=1)
    p.add_argument('--output',default='replay_results.json')
    args=p.parse_args()
    assert checker.source_sha256()==args.expect_sha256,'checker anchor mismatch'
    rows=json.loads((ROOT/'demo/index.json').read_text())
    with ProcessPoolExecutor(max_workers=args.jobs) as ex:
        results={}
        for name,r in ex.map(run,[(row,args.expect_sha256) for row in rows]):
            print(name,r['verdict'],r['seconds'],flush=True)
            results[name]=r
    Path(args.output).write_text(json.dumps({'pass':True,'count':len(results),'results':results},indent=2)+'\n')
