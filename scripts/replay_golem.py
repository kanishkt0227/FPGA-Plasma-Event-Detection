"""Replay GOLEM 34417 in the existing RTL. Run from the repository root.
python scripts/replay_golem.py path/to/basig_diagnostics_processed.csv --xsim
"""
import csv
import hashlib
import sys
from pathlib import Path
from types import SimpleNamespace
from frames import verify
from live import Live
from simulate import simulate

SOURCE = "https://golem.fjfi.cvut.cz/shots/34417/Diagnostics/BasicDiagnostics/basig_diagnostics_processed.csv"
SHA256 = "8418632a71761dba64b1497afc9911fb1bf80104d8180f1bb85eb26f61bc476c"


def replay(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256:
        raise ValueError("Expected the unmodified GOLEM 34417 CSV from " + SOURCE)
    with path.open(newline="") as f:
        raw = list(csv.DictReader(f))
    times = [float(r["Time"]) for r in raw]  # ms
    volts = [float(r["U_loop"]) for r in raw]
    assert len(volts) == 24000 and all(abs(b-a-.001)<.00001 for a,b in zip(times,times[1:]))
    # Fixed 5 mV/count mapping. No fitting, pulse injection or retuning.
    x = [round(200 + 200*v) for v in volts]
    assert min(x)>=0 and max(x)<=4095
    build = Path("build")
    build.mkdir(exist_ok=True)
    dest = Path("results/golem34417")
    dest.mkdir(parents=True, exist_ok=True)
    model = Live()
    with (build/"live_in.txt").open("w") as f:
        print(len(x)+1, file=f)
        print(1,0,0,model.step(1,0,0),file=f)
        for code in x:
            print(0,1,code,model.step(0,1,code),file=f)
    simulate("live_tb",["rtl/live_detector.v","tb/live_tb.sv"])
    hits = list(map(int,(build/"live_out.txt").read_text().splitlines()))
    assert len(hits)==len(x)+1 and hits[0]==0
    live = [i for i,y in enumerate(hits[1:]) if y]
    blocks = [SimpleNamespace(samples=x[i:i+256]) for i in range(0,len(x)-255,256)]
    positions = verify(blocks)
    assert len(positions) == len(blocks) == 93
    buffered = [j*256+p for j,p in enumerate(positions) if p>=0]
    with (dest/"candidates.csv").open("w",newline="") as f:
        w = csv.writer(f,lineterminator="\n")
        w.writerow(["mode","sample_index","signal_time_ms","input_code"])
        for name,indices in [("live",live),("buffered",buffered)]:
            for i in indices:
                w.writerow([name,i,format(times[i],".9f"),x[i]])
    with (dest/"frames.csv").open("w",newline="") as f:
        w = csv.writer(f,lineterminator="\n")
        w.writerow(["frame","first_sample","local_index_or_minus_one","live_count"])
        for j,p in enumerate(positions):
            w.writerow([j,j*256,p,sum(j*256<=i<(j+1)*256 for i in live)])
    print(f"Live: {len(live)} triggers / {len(x)} samples")
    print(f"Buffered: {len(buffered)} positive frames / {len(blocks)}, {len(x)%256} trailing samples excluded")
    print(f"Range: {min(x)} to {max(x)} ADC counts. No ground-truth labels or F1.")

if __name__ == "__main__":
    replay(Path(sys.argv[1]))

