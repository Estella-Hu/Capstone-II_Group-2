"""One TRAIN pass, then one EVAL pass with continuously writable schema memory."""
import os,subprocess
from run_growing_memory_v2 import ROOT,UP,OUT,now,write
def main():
    os.umask(0o077)
    python=UP/'.venv/bin/python';runner=ROOT/'multiturn/run_growing_memory_v2.py'
    if not (OUT/'injection_complete.json').exists():
        print(now(),'Starting 12 TRAIN ladders, every rung once, Claude validation-gated saves.',flush=True)
        subprocess.run([str(python),str(runner),'--phase','inject','--runs','1'],cwd=ROOT,check=True)
    print(now(),'Starting 20 EVAL ladders once; memory remains writable.',flush=True)
    subprocess.run([str(python),str(runner),'--phase','eval','--runs','1'],cwd=ROOT,check=True)
if __name__=='__main__':main()
