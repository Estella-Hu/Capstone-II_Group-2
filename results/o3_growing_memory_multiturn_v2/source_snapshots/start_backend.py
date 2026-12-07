import os,re,socket,subprocess
from pathlib import Path
from dotenv import dotenv_values
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[2];UP=ROOT/'pneuma-seeker-untouched';TEAM=ROOT/'Capstone-II_Group-2'
with socket.socket() as probe:probe.bind(('127.0.0.1',8005))
env=os.environ.copy()
for key in re.findall(r'getenv\("([A-Z_0-9]+)"',(UP/'src/pneuma_seeker/shared/config.py').read_text()):env.pop(key,None)
for key in ['OPENAI_BASE_URL','OPENAI_API_BASE','PYTHONPATH','PYTHONHOME','PGOPTIONS']:env.pop(key,None)
env.update({k:v for k,v in dotenv_values(UP/'.env').items() if v is not None})
env.update(ENABLE_MEMORY_LAYER='false',ENABLE_MEMORY_AUTO_EXTRACTION='false',SCHEMA_MEMORY_LIFECYCLE='off',ENABLE_AGENT_LEARNING_CACHE='false',LLM_PATH='o3-2025-04-16',PGSSLMODE='prefer')
env['SCHEMA_MEMORY_VARIANT']='c'
env['SCHEMA_VALIDATION_MODEL']='claude-sonnet-4-6'
env.pop('SCHEMA_MEMORY_FREEZE',None)
env['PYTHONPATH']=os.pathsep.join([str(OUT/'runtime'),str(UP/'src'),str(TEAM)])
os.umask(0o077)
with (OUT/'backend.private.log').open('ab') as log:
    p=subprocess.Popen([str(UP/'.venv/bin/python'),'-m','uvicorn','observed_growing_memory:app','--host','127.0.0.1','--port','8005'],cwd=UP/'src/pneuma_seeker',env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
(OUT/'backend.pid').write_text(str(p.pid)+'\n');print('Dedicated growing-memory backend started',p.pid)
