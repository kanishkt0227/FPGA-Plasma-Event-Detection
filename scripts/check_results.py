"""Re-score saved RTL outputs and estimate trace-level sampling uncertainty."""
import csv
import random
from collections import Counter
from pathlib import Path
from experiment import RESULTS, generate, score, metrics, write_csv
from frames import SETS


def rows(name):
    with (RESULTS/name).open() as f:
        return list(csv.DictReader(f))


def interval(scores):
    # Resample complete traces with replacement. Equal outcomes are pooled.
    rng=random.Random(611)
    counts=Counter(s[:3] for s in scores)
    outcomes, weights=zip(*counts.items())
    values=[]
    for _ in range(2000):
        sample=Counter(rng.choices(outcomes,weights=weights,k=len(scores)))
        tp,fp,fn=[sum(q[i]*n for q,n in sample.items()) for i in range(3)]
        values.append(2*tp/(2*tp+fp+fn))
    values.sort()
    return round(values[49],6), round(values[1949],6)


if __name__=='__main__':
    output=[]
    for mode in ['frame','live']:
        events=rows(mode+'_events.csv')
        summary=rows(mode+'_summary.csv')
        for name,seed,reps in SETS:
            traces=generate(seed,reps)
            selected=[e for e in events if e['set']==name]
            scores=[]
            for i,(t,e) in enumerate(zip(traces,selected,strict=True)):
                assert int(e['id'])==i
                if mode=='frame':
                    p=int(e['index'])
                    assert -1<=p<=255
                    hits=[] if p<0 else [p]
                else:
                    hits=list(map(int,e['hits'].split()))
                    assert all(0<=p<=255 for p in hits)
                    assert all(b-a>=16 for a,b in zip(hits,hits[1:]))
                row=score(t,hits)
                assert row[:3]==tuple(int(e[k]) for k in ['tp','fp','fn'])
                scores.append(row)
            total=metrics(scores)
            expected=next(r for r in summary if r['set']==name and r['group']=='all')
            assert total[:6]==[float(expected[k]) for k in ['tp','fp','fn','precision','recall','f1']]
            output.append([mode,name,total[5],*interval(scores)])
            print(*output[-1])
    write_csv('uncertainty.csv','mode set f1 lower95 upper95',output)

