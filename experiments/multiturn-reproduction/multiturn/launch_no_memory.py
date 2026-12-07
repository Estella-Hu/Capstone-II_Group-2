"""Run each EVAL question once, resuming saved turns."""
import os,subprocess
from run_no_memory import ROOT,UP,OUT,now
def main():
    os.umask(0o077)
    print(now(),"Continuing 20 questions x 1 repetition.",flush=True)
    subprocess.run([str(UP/'.venv/bin/python'),str(ROOT/'multiturn/run_no_memory.py'),'--runs','1'],check=True,cwd=ROOT)
if __name__=='__main__':main()
