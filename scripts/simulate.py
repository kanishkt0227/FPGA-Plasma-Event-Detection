"""Use --xsim on Windows inside a Vivado command shell or when its bin is on PATH."""
import os
import subprocess
import sys
from pathlib import Path


def simulate(top, sources, wave=False):
    if '--xsim' in sys.argv:
        suffix = '.bat' if os.name == 'nt' else ''
        snapshot = top + '_check'
        for name, args in [('xvlog', ['-sv',*sources]),
                           ('xelab', [top,'-s',snapshot]),
                           ('xsim', [snapshot,'-runall'])]:
            subprocess.run([name+suffix,*args],check=True)
        if 'PASS:' not in Path('xsim.log').read_text(errors='replace'):
            raise RuntimeError('No successful XSim completion')
    else:
        binary = 'build/' + top
        subprocess.run(['iverilog','-g2012','-Wall','-s',top,'-o',binary,*sources],check=True)
        subprocess.run(['vvp',binary]+(['+wave'] if wave else []),check=True)
