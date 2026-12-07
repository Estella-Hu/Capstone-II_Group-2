"""Change repetition count at a durable turn boundary without resending agent turns."""
import json,os,signal,subprocess,time,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Capstone-II_Group-2/results/o3_no_memory_multiturn_v1'
def main():
    parent=int((OUT/'worker.pid').read_text())
    listing=subprocess.check_output(['ps','-axo','pid=,ppid=,command='],text=True)
    workers=[int(line.split()[0]) for line in listing.splitlines() if len(line.split())>2 and line.split()[1]==str(parent) and 'multiturn/run_no_memory.py' in line]
    assert len(workers)==1;worker=workers[0]
    while True:
        os.kill(worker,signal.SIGSTOP)
        try:
            status=json.loads((OUT/'status.json').read_text());active=status['active']
            path=OUT/'evaluation'/f'run_{active["run"]:02d}'/active['question']/f'turn_{active["turn"]:02d}'/'attempt.json'
            complete=path.exists() and json.loads(path.read_text()).get('server_status')=='completed'
            if complete:break
        except (KeyError,TypeError,ValueError):pass
        os.kill(worker,signal.SIGCONT);time.sleep(1)
    os.kill(parent,signal.SIGTERM);os.kill(worker,signal.SIGKILL)
    repair=OUT/'repairs/single_repetition'
    if (OUT/'source_snapshots').exists():shutil.move(str(OUT/'source_snapshots'),str(repair/'source_snapshots_before'))
    for name in ['config.json','evaluation_order.json']:
        if (OUT/name).exists():shutil.copy2(OUT/name,repair/name)
    with (OUT/'worker.log').open('ab') as log:
        process=subprocess.Popen([str(ROOT/'pneuma-seeker-untouched/.venv/bin/python'),str(ROOT/'multiturn/launch_no_memory.py')],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    (OUT/'worker.pid').write_text(str(process.pid)+'\n')
    (repair/'resume_receipt.json').write_text(json.dumps({'preserved_completed_agent_turn':active,'agent_rerun':False,'new_worker_pid':process.pid,'runs':1,'planned':20},indent=2))
if __name__=='__main__':main()
