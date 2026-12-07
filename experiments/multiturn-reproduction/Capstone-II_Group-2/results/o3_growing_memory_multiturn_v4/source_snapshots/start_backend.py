import json
import os
import re
import socket
import subprocess
from pathlib import Path

from dotenv import dotenv_values

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
UP = ROOT / "pneuma-seeker-untouched"
TEAM = ROOT / "Capstone-II_Group-2"
PLAN = json.loads((OUT / "plan.json").read_text())
PORT = PLAN["planned_backend_port"]
DATABASE = PLAN["planned_postgres_db"]
CLAUDE_BIN = OUT / "runtime" / "bin"


def start_backend():
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        probe.bind(("127.0.0.1", PORT))

    env = os.environ.copy()
    config_source = (UP / "src/pneuma_seeker/shared/config.py").read_text()
    for key in re.findall(r'getenv\("([A-Z_0-9]+)"', config_source):
        env.pop(key, None)
    for key in ("OPENAI_BASE_URL", "OPENAI_API_BASE", "PYTHONPATH", "PYTHONHOME", "PGOPTIONS"):
        env.pop(key, None)
    env.update({key: value for key, value in dotenv_values(UP / ".env").items() if value is not None})
    env.update(
        PATH=os.pathsep.join((str(CLAUDE_BIN), env["PATH"])),
        POSTGRES_DB=DATABASE,
        ENABLE_MEMORY_LAYER="false",
        ENABLE_MEMORY_AUTO_EXTRACTION="false",
        SCHEMA_MEMORY_LIFECYCLE="off",
        ENABLE_AGENT_LEARNING_CACHE="false",
        LLM_PATH=PLAN["model"],
        PGSSLMODE="prefer",
        SCHEMA_MEMORY_VARIANT="c",
        SCHEMA_VALIDATION_MODEL=PLAN["judge_model"],
        PYTHONPATH=os.pathsep.join(map(str, (OUT / "runtime", UP / "src", TEAM))),
    )
    env.pop("SCHEMA_MEMORY_FREEZE", None)

    with (OUT / "backend.private.log").open("ab") as log:
        process = subprocess.Popen(
            [
                str(UP / ".venv/bin/python"), "-m", "uvicorn", "observed_growing_memory:app",
                "--host", "127.0.0.1", "--port", str(PORT),
            ],
            cwd=UP / "src/pneuma_seeker",
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    (OUT / "backend.pid").write_text(f"{process.pid}\n")
    print(f"Started v4 backend, PID {process.pid}", flush=True)
    return process


if __name__ == "__main__":
    os.umask(0o077)
    start_backend()
