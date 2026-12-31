"""Reproduce gate selection using development seeds only. Requires NumPy."""
from itertools import product
import numpy as np
from experiment import generate, RESULTS, write_csv


def dataset(seed, repeats):
    traces = generate(seed, repeats)
    x = np.array([t.samples for t in traces], dtype=np.int64)
    start = np.array([t.start for t in traces])
    end = start + np.array([t.width for t in traces])
    return x, start, end


def sweep_frame():
    x, start, end = dataset(113, 300)
    a = x[:, :128].sum(1)[:, None]
    b = x[:, 128:].sum(1)[:, None]
    y = x - (a*128 + (np.arange(256)-64)*(b-a))//16384
    candidates = []
    for w in (2,6,12):
        windows = np.lib.stride_tricks.sliding_window_view(y, w, axis=1)
        sums = windows.sum(2)
        sums[windows.max(2)>250] = -1
        sums[:,:16] = -1
        candidates.append((sums.max(1), sums.argmax(1) + w//2 - 1))
    scores, positions = map(np.array,zip(*candidates))
    for gates in product(range(86,115,2), range(164,225,8), range(240,361,16)):
        z = scores - np.array(gates)[:,None]
        p = positions[z.argmax(0),np.arange(len(start))]
        valid = z.max(0)>=0
        tp = (valid & (p>=start) & (p<end)).sum()
        yield [*gates,tp,valid.sum()-tp,(end>start).sum()-tp]


def sweep_live():
    x, start, end = dataset(115, 100)
    c = np.pad(x.cumsum(1), ((0,0),(1,0)))
    means = (c[:,16:]-c[:,:-16])//16
    bad = np.pad((x[:,16:]-means[:,:-1]>250).cumsum(1), ((0,0),(1,0)))
    scores = []
    for w in (2,6,12):
        diff = c[:,16+w:]-c[:,16:-w]-w*means[:,:-w]
        diff[bad[:,w:]!=bad[:,:-w]] = -1000
        scores.append(np.pad(diff, ((0,0),(15+w,0)),constant_values=-1000))
    for gates in product(range(110,151,6),range(200,311,12),range(340,511,24)):
        event = (scores[0]>=gates[0])|(scores[1]>=gates[1])|(scores[2]>=gates[2])
        # Fast development proxy groups threshold crossings into runs.
        trace, i = np.nonzero(event & ~np.pad(event[:,:-1],((0,0),(1,0))))
        keep = np.r_[True,(trace[1:]!=trace[:-1])|(i[1:]-i[:-1]>=16)]
        tp = np.unique(trace[keep & (i>=start[trace]) & (i<end[trace])]).size
        yield [*gates,tp,keep.sum()-tp,(end>start).sum()-tp]


if __name__=='__main__':
    RESULTS.mkdir(exist_ok=True)
    for mode, sweep in [('frame',sweep_frame),('live',sweep_live)]:
        rows = [[a,b,c,tp,fp,fn,2*tp/(2*tp+fp+fn)] for a,b,c,tp,fp,fn in sweep()]
        # Equal scores retain the first ascending gate combination.
        print(mode, max(rows,key=lambda row:row[-1]))
        write_csv(mode+'_development.csv','gate2 gate6 gate12 tp fp fn f1',rows)

