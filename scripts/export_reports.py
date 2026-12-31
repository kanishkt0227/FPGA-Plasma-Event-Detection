"""Export routed reports without machine-specific host names."""
from pathlib import Path
import re

out = Path('results/vivado')
out.mkdir(exist_ok=True)
for top in ('live_core', 'frame_core', 'fixed_detector', 'adaptive_detector'):
    for kind in ('timing','route','util'):
        src = Path('build') / f'{top}_{kind}.rpt'
        text = src.read_text()
        if kind=='route':
            assert re.search(r'nets with routing errors\.+\s*:\s*0\s*:',text)
        if kind=='timing' and top.endswith('_core'):
            assert 'All user specified timing constraints are met' in text
            assert 'unconstrained_internal_endpoints (0)' in text
        clean = re.sub(r'^\| Host +: .*$', '| Host         : omitted',text,flags=re.M)
        (out/src.name).write_text(clean)
