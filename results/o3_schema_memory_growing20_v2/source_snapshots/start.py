import os,re,subprocess
from pathlib import Path
from dotenv import dotenv_values
ROOT=Path('.')
UP=ROOT/'pneuma-seeker-untouched'
OUT=Path(__file__).resolve().parent
TEAM=ROOT/'Capstone-II_Group-2'
env=os.environ.copy()
for key in re.findall(r'getenv\("([A-Z_0-9]+)"',(UP/'src/pneuma_seeker/shared/config.py').read_text()):
    env.pop(key,None)
for key in ['OPENAI_BASE_URL','OPENAI_API_BASE','PYTHONPATH','PYTHONHOME','PGOPTIONS','NEXT_PUBLIC_PNEUMA_API_BASE']:
    env.pop(key,None)
env.update({k:v for k,v in dotenv_values(UP/'.env').items() if v is not None})
assert env['LLM_PATH']=='o3-2025-04-16'
env['PGSSLMODE']='prefer'
env['SCHEMA_MEMORY_LIFECYCLE']='off'
for key in ['SCHEMA_MEMORY_VARIANT','SCHEMA_MEMORY_FREEZE']:
    env.pop(key,None)
env['PYTHONPATH']=os.pathsep.join([str(OUT/'runtime'),str(UP/'src'),str(TEAM)])
log=OUT/'backend.log';log.touch(mode=0o600,exist_ok=True);log.chmod(0o600)
with log.open('a') as f:
    p=subprocess.Popen([str(UP/'.venv/bin/python'),'-m','uvicorn','matched_schema_app:app','--host','127.0.0.1','--port','8001'],cwd=UP/'src/pneuma_seeker',env=env,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
(OUT/'backend.pid').write_text(str(p.pid)+'\n')
print('Matched o3 Schema backend PID',p.pid)
