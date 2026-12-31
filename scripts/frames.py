"""Independent block model, directed tests and RTL scoring. Python 3.10+."""
import random
from simulate import simulate
from experiment import BUILD, RESULTS, generate, write_csv, score, metrics

WIDTHS = (2, 6, 12)
GATES = (96, 204, 336)
SETS = [('original',29,20), ('fresh',20261231,200), ('audit',70123,200)]


def residuals(samples):
    a, b = sum(samples[:128]), sum(samples[128:])
    return [x - (a*128 + (b-a)*(i-64))//16384 for i,x in enumerate(samples)]


def candidates(samples):
    y = residuals(samples)
    for w in WIDTHS:
        # Direct window search, independent of the hardware rolling sums.
        yield max(((sum(y[i:i+w]), -(i+w//2-1)) for i in range(16,257-w)
                   if max(y[i:i+w]) <= 250), default=(0,0))


def predict(samples):
    value, index = max(((v-g,-p) for (v,p),g in zip(candidates(samples),GATES)),
                       key=lambda item:item[0])
    return index if value >= 0 else -1


def edge_cases():
    for x in [0,2000,4095]:
        yield [x]*256
    for a,b in [(0,4095),(4095,0)]:
        yield [a]*128+[b]*128
    for i in (0,15,16,17,126,128,254):
        for height in (48,96,250,255,300):
            x = [2000]*256
            x[i:i+2] = [2000+height]*2
            yield x
    rng=random.Random(302)
    for _ in range(64):
        yield [rng.randrange(4096) for _ in range(256)]


def verify(traces):
    extra=list(edge_cases())
    records=extra+[t.samples for t in traces]
    with (BUILD/'frames.txt').open('w') as f:
        print(len(records),file=f)
        for x in records:
            print(predict(x),*x,file=f)
    simulate('frame_tb',['rtl/frame_detector.v','tb/frame_tb.sv'])
    data=list(map(int,(BUILD/'locations.txt').read_text().splitlines()))
    if len(data)!=len(records):
        raise RuntimeError('Incomplete simulation')
    return data[len(extra):]


def evaluate(sets, locations):
    details,summary=[],[]
    for name,traces in sets:
        hits, locations=locations[:len(traces)],locations[len(traces):]
        groups={}
        for i,(t,p) in enumerate(zip(traces,hits,strict=True)):
            tp,fp,fn,_=score(t,[p] if p>=0 else [])
            details.append([name,i,t.drift,t.start,t.height,t.width,t.spike,p,tp,fp,fn])
            for group in ['all','drift' if t.drift else 'flat']+(
                [f'height_{t.height}',f'width_{t.width}',f'{t.height}x{t.width}']
                if t.width else ['controls']):
                groups.setdefault(group,[]).append((tp,fp,fn,0 if tp else None))
        for group,rows in groups.items():
            summary.append([name,group,len(rows),*metrics(rows)[:6]])
            if group in ['all','drift','flat','controls','48x2']:
                print(*summary[-1])
    write_csv('frame_events.csv','set id drift start height width spike index tp fp fn',details)
    write_csv('frame_summary.csv','set group traces tp fp fn precision recall f1',summary)


if __name__=='__main__':
    BUILD.mkdir(exist_ok=True)
    RESULTS.mkdir(exist_ok=True)
    sets=[(name,generate(seed,reps)) for name,seed,reps in SETS]
    evaluate(sets,verify([t for _,ts in sets for t in ts]))

