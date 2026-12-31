"""Generate the benchmark, tune on development traces and check both RTL outputs."""
import csv
import random
import statistics
from simulate import simulate
from pathlib import Path
from dataclasses import dataclass
from itertools import product

BUILD = Path("build")
RESULTS = Path("results")
BASE = 2000
MODES = ("fixed", "adaptive")


@dataclass
class Trace:
    samples: list
    drift: int
    start: int
    height: int
    width: int
    spike: int


def generate(seed, repeats):
    rng = random.Random(seed)
    cases = list(product((48, 96, 192), (2, 6, 12))) + [(0, 0)]
    traces = []
    for rep in range(repeats):
        for height, width in cases:
            for drifting in (False, True):
                drift = rng.choice([-160, 160]) if drifting else 0
                start = rng.randint(40, 224) if width else -1
                spike = rng.choice([i for i in range(20, 254)
                                    if not width or abs(i-start) > 16])
                x = []
                for i in range(256):
                    value = BASE + drift*i/255 + rng.gauss(0, 20)
                    if start <= i < start + width:
                        value += height
                    if i == spike:
                        value += 300
                    x.append(max(0, min(4095, round(value))))
                traces.append(Trace(x, drift, start, height, width, spike))
    return traces


class Model:
    """Recompute the mean from scratch, independently of the RTL running sum."""
    def __init__(self):
        self.window = []
        self.runs = [0, 0]

    def step(self, reset, valid, x, threshold, margin):
        hits = [0, 0]
        if reset:
            self.__init__()
        elif valid:
            if len(self.window) == 16:
                limits = (threshold, sum(self.window)//16 + margin)
                for j, limit in enumerate(limits):
                    self.runs[j] = self.runs[j]+1 if x > limit else 0
                    hits[j] = int(self.runs[j] == 2)
                self.window.pop(0)
            self.window.append(x)
        return hits


def score(trace, hits):
    # One injected event at most. Charge any repeat triggers as false positives.
    matched = [i for i in hits if trace.start <= i < trace.start+trace.width]
    tp = int(bool(matched))
    return (tp, len(hits)-tp, int(trace.width > 0)-tp,
            matched[0]-trace.start if matched else None)


def metrics(rows):
    tp, fp, fn = [sum(r[k] for r in rows) for k in range(3)]
    latencies = sorted(r[3] for r in rows if r[3] is not None)
    return [tp, fp, fn, round(tp/max(1, tp+fp), 6), round(tp/max(1, tp+fn), 6),
            round(2*tp/max(1, 2*tp+fp+fn), 6),
            statistics.median(latencies) if tp else "",
            latencies[(95*tp-1)//100] if tp else ""]


def write_csv(name, header, rows):
    with (RESULTS / name).open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header.split())
        w.writerows(rows)


METRICS = "tp fp fn precision recall f1 median_delay p95_delay"


def tune(dev):
    sweep = []
    for offset in range(16, 241, 4):
        scores = [[], []]
        for t in dev:
            model = Model()
            outputs = [model.step(0, 1, x, BASE+offset, offset) for x in t.samples]
            for j in range(2):
                hits = [i for i, pair in enumerate(outputs) if pair[j]]
                scores[j].append(score(t, hits))
        for j, name in enumerate(MODES):
            sweep.append([name, offset, *metrics(scores[j])])
    write_csv("development.csv", "detector offset "+METRICS, sweep)
    # Largest F1, then fewest false positives, then smallest offset.
    best = [max((row for row in sweep if row[0] == name),
                key=lambda row: (row[7], -row[3], -row[1])) for name in MODES]
    return BASE+best[0][1], best[1][1]


def exercise():
    # Reset, warm-up, equality, gaps, long pulse and a second pulse.
    yield 1, 1, 4095, 2100, 100
    for x in [2000]*16 + [2100, 2300, None, 2300, 2300, 2000, 2500, 2500]:
        yield 0, int(x is not None), x or 0, 2100, 100
    for base in (4095, 0, 4090):
        yield 1, 0, 0, 4094, 50
        for x in [base]*20 + [4095, 4095, 0, 0, 4095, 4095]:
            yield 0, 1, x, 4094, 50
    rng = random.Random(97)
    for _ in range(4096):
        yield (int(rng.random() < .02), int(rng.random() < .8),
               rng.randrange(4096), rng.randrange(4096), rng.randrange(4096))


def verify(traces, threshold, margin):
    model = Model()
    extra = list(exercise())
    with (BUILD/"input.txt").open("w") as f:
        def send(*inputs):
            print(*inputs, *model.step(*inputs), file=f)
        for inputs in extra:
            send(*inputs)
        for t in traces:
            send(1, 0, 0, threshold, margin)
            for x in t.samples:
                send(0, 1, x, threshold, margin)
    simulate('detectors_tb',['rtl/event_validator.v','rtl/fixed_detector.v','rtl/adaptive_detector.v','tb/detectors_tb.sv'], wave=True)
    data = (BUILD/"output.txt").read_text().splitlines()
    if len(data) != len(extra)+257*len(traces):
        raise ValueError("Incomplete RTL run")
    # Hand-checked trigger positions in the first sequence, including a valid gap.
    assert [i for i in range(25) if data[i] != "00"] == [20, 24]
    assert data[20] == data[24] == "11"
    return [data[i+1:i+257] for i in range(len(extra), len(data), 257)]


def evaluate(test, outputs):
    individual, summary = [], []
    groups = {"all": lambda t: True, "flat": lambda t: not t.drift,
              "drift": lambda t: bool(t.drift), "controls": lambda t: not t.width}
    for height in (48, 96, 192):
        groups[f"height_{height}"] = lambda t, h=height: t.height == h
    for width in (2, 6, 12):
        groups[f"width_{width}"] = lambda t, w=width: t.width == w
    for j, name in enumerate(MODES):
        scores = []
        for i, (t, stream) in enumerate(zip(test, outputs, strict=True)):
            hits = [k for k, pair in enumerate(stream) if pair[j] == "1"]
            scores.append(score(t, hits))
            individual.append([i, name, t.drift, t.start, t.height, t.width,
                               t.spike, " ".join(map(str, hits)), *scores[-1]])
        for group, select in groups.items():
            rows = [s for t, s in zip(test, scores) if select(t)]
            summary.append([name, group, len(rows), *metrics(rows)])
            print(*summary[-1])
    write_csv("events.csv", "id detector drift start height width spike triggers tp fp fn delay",
              individual)
    write_csv("summary.csv", "detector group traces "+METRICS, summary)


if __name__ == "__main__":
    BUILD.mkdir(exist_ok=True)
    RESULTS.mkdir(exist_ok=True)
    dev = generate(11, 5)
    threshold, margin = tune(dev)
    print("Fixed threshold:", threshold, "Adaptive margin:", margin, flush=True)
    test = generate(29, 20)
    streams = verify(dev+test, threshold, margin)
    evaluate(test, streams[len(dev):])
