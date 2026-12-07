"""Launch upstream Pneuma with the team's additive storage routes."""
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import dotenv_values, load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env", override=True)
# Keep native numeric libraries from occupying every core on developer laptops.
for variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                 "NUMBA_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(variable, "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
# Desktop agent environments may export a local tool-enabled proxy. Pneuma
# needs ordinary model text and must use its own locally configured endpoint.
os.environ["OPENAI_BASE_URL"] = (
    dotenv_values(ROOT / ".env").get("OPENAI_BASE_URL")
    or "https://api.openai.com/v1"
)
UPSTREAM = Path(os.getenv("PNEUMA_UPSTREAM_PATH", str(ROOT / "pneuma-seeker"))).resolve()
if not (UPSTREAM / "src/pneuma_seeker/main.py").exists():
    raise RuntimeError("Set PNEUMA_UPSTREAM_PATH to the pinned Pneuma backend checkout")

# Upstream uses relative paths for datasets, indices, and bootstrap config.
sys.path.insert(0, str(UPSTREAM / "src"))
os.chdir(UPSTREAM / "src/pneuma_seeker")

from backend.model_compat import install_model_compatibility  # noqa: E402
install_model_compatibility()

from pneuma_seeker.main import app, lifespan as upstream_lifespan  # noqa: E402
from backend.schema_memory import init_db, router  # noqa: E402
from backend.schema_chat import install_context_prompt, router as schema_chat_router  # noqa: E402


@asynccontextmanager
async def lifespan(application):
    async with upstream_lifespan(application):
        init_db()
        init_experiment_db()
        yield


app.router.lifespan_context = lifespan
app.include_router(router, prefix="/api")
from backend.schema_lifecycle import router as schema_lifecycle_router  # noqa: E402
app.include_router(schema_lifecycle_router, prefix="/api")
install_context_prompt()
from backend.grounded_response import install_grounded_response  # noqa: E402
install_grounded_response()
app.include_router(schema_chat_router, prefix="/api")

from backend.experiment_logging import init_db as init_experiment_db, router as experiment_router  # noqa: E402
from backend.experiment_trace import install_execution_trace, install_prompt_trace  # noqa: E402
install_execution_trace()
install_prompt_trace()
app.include_router(experiment_router, prefix="/api")

from backend.conversation_logging import install_chat_logging, router as conversation_log_router  # noqa: E402
app.include_router(conversation_log_router, prefix="/api")
install_chat_logging(app)
