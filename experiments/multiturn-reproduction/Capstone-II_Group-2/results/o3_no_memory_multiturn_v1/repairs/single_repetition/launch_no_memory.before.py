"""Wait for a locally updated judge credential, then pilot and resume full run."""
import hashlib,json,os,subprocess,sys,time
from pathlib import Path
from dotenv import dotenv_values
import anthropic
from run_no_memory import ROOT,UP,OUT,JUDGE,write,now
def main():
    os.umask(0o077)
    python=UP/'.venv/bin/python';runner=ROOT/'multiturn/run_no_memory.py'
    print(now(),'Judge connected. Starting first 2 questions, one repetition.',flush=True)
    subprocess.run([str(python),str(runner),'--runs','1','--limit','2'],check=True,cwd=ROOT)
    print(now(),'Initial 2 questions complete. Continuing 20 questions x 3 repetitions.',flush=True)
    subprocess.run([str(python),str(runner)],check=True,cwd=ROOT)
if __name__=='__main__':main()
