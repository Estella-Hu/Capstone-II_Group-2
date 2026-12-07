"""Original chat endpoint with observational logging only; no schema context hooks."""
from contextlib import asynccontextmanager
from pneuma_seeker.main import app,lifespan as upstream_lifespan
from backend.experiment_logging import init_db, router as experiment_router
from backend.conversation_logging import install_chat_logging,router
from backend.experiment_trace import install_execution_trace,install_prompt_trace
from pathlib import Path
from pneuma_seeker.routers.chat import pneuma_db
# Separate pinned data and workspace roots; upstream prompts/agent code unchanged.
experiment_root=Path(__file__).resolve().parents[4]
pneuma_db.dataset_db_path=experiment_root/'multiturn/datasets'
pneuma_db.workspace_db_path=Path(__file__).resolve().parents[1]/'workspaces'
pneuma_db.workspace_manager.workspace_db_path=pneuma_db.workspace_db_path
@asynccontextmanager
async def lifespan(application):
    async with upstream_lifespan(application):
        init_db()
        yield
app.router.lifespan_context=lifespan
app.include_router(router,prefix='/api')
app.include_router(experiment_router,prefix='/api')
install_execution_trace()
install_prompt_trace()
install_chat_logging(app)
