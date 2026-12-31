"""Cycle check and score the streaming window detector."""
from experiment import BUILD, RESULTS, exercise, generate, score, metrics, write_csv, METRICS
from frames import SETS
from simulate import simulate


class Live:
    def __init__(self):
        self.x=[]
        self.last=-16
        self.spike=-1

    def step(self,rst,valid,x):
        if rst:
            self.__init__()
            return 0
        if not valid:
            return 0
        i=len(self.x)
        self.x.append(x)
        if i<16:
            return 0
        if x>sum(self.x[-17:-1])//16+250:
            self.spike=i
        for w,g in [(2,122),(6,248),(12,460)]:
            if i+1-w>=16 and i-self.spike>=w:
                mean=sum(self.x[-16-w:-w])//16
                if sum(self.x[-w:])>=w*mean+g:
                    pulse=int(i-self.last>=16)
                    self.last=i
                    return pulse
        return 0


if __name__=='__main__':
    BUILD.mkdir(exist_ok=True)
    RESULTS.mkdir(exist_ok=True)
    model=Live()
    tests=list(exercise())
    sets=[(name,generate(seed,reps)) for name,seed,reps in SETS]
    n=len(tests)+sum(257*len(ts) for _,ts in sets)
    with (BUILD/'live_in.txt').open('w') as f:
        print(n,file=f)
        for r,v,x,_,_ in tests:
            print(r,v,x,model.step(r,v,x),file=f)
        for _,ts in sets:
            for t in ts:
                print(1,0,0,model.step(1,0,0),file=f)
                for x in t.samples:
                    print(0,1,x,model.step(0,1,x),file=f)
    simulate('live_tb',['rtl/live_detector.v','tb/live_tb.sv'])
    outputs=(BUILD/'live_out.txt').read_text().splitlines()
    if len(outputs)!=n:
        raise RuntimeError('Truncated live output')
    k=len(tests)
    summary=[]
    details=[]
    for name,ts in sets:
        groups={}
        for i,t in enumerate(ts):
            hits=[j for j,v in enumerate(outputs[k+1:k+257]) if v=='1']
            k+=257
            row=score(t,hits)
            details.append([name,i,' '.join(map(str,hits)),*row])
            for group in ['all','drift' if t.drift else 'flat',
                          f'{t.height}x{t.width}' if t.width else 'controls']:
                groups.setdefault(group,[]).append(row)
        for group,rows in groups.items():
            summary.append([name,group,len(rows),*metrics(rows)])
            if group=='all':
                print(*summary[-1])
    write_csv('live_events.csv','set id hits tp fp fn delay',details)
    write_csv('live_summary.csv','set group traces '+METRICS,summary)
