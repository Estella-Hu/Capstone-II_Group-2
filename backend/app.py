"""Launch upstream Pneuma with the team's additive storage routes."""
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
UPSTREAM = Path(os.getenv("PNEUMA_UPSTREAM_PATH", str(ROOT / "pneuma-seeker"))).resolve()
if not (UPSTREAM / "src/pneuma_seeker/main.py").exists():
    raise RuntimeError("Set PNEUMA_UPSTREAM_PATH to the pinned Pneuma backend checkout")

# Upstream uses relative paths for datasets, indices, and bootstrap config.
sys.path.insert(0, str(UPSTREAM / "src"))
os.chdir(UPSTREAM / "src/pneuma_seeker")

from pneuma_seeker.main import app, lifespan as upstream_lifespan  # noqa: E402
from backend.schema_memory import init_db, router  # noqa: E402


@asynccontextmanager
async def lifespan(application):
    async with upstream_lifespan(application):
        init_db()
        yield


app.router.lifespan_context = lifespan
app.include_router(router, prefix="/api")
