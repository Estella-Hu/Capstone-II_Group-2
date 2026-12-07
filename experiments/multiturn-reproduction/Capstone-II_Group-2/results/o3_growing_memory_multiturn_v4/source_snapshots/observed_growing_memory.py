"""Pinned Pneuma with schema retrieval and existing Claude admission gate."""
from contextlib import asynccontextmanager
from pneuma_seeker.main import app,lifespan as upstream_lifespan
from backend.experiment_logging import init_db, router as experiment_router
from backend.schema_memory import init_db as init_memory, router as storage_router
from backend.schema_chat import install_context_prompt, router as schema_router
from backend.schema_lifecycle import router as lifecycle_router
from backend.conversation_logging import install_chat_logging,router
from backend.experiment_trace import install_execution_trace,install_prompt_trace
from pathlib import Path
from pneuma_seeker.routers.chat import pneuma_db
# Separate pinned data and workspace roots; upstream prompts/agent code unchanged.
run_directory = Path(__file__).resolve().parents[1]
experiment_root = run_directory.parents[1]
pneuma_db.dataset_db_path=experiment_root/'multiturn/datasets'
pneuma_db.workspace_db_path=run_directory / 'workspaces'
pneuma_db.workspace_manager.workspace_db_path=pneuma_db.workspace_db_path
@asynccontextmanager
async def lifespan(application):
    async with upstream_lifespan(application):
        init_db()
        init_memory()
        yield
app.router.lifespan_context=lifespan
app.include_router(router,prefix='/api')
app.include_router(experiment_router,prefix='/api')
app.include_router(storage_router,prefix='/api')
app.include_router(schema_router,prefix='/api')
app.include_router(lifecycle_router,prefix='/api')
install_context_prompt()
install_execution_trace()
install_prompt_trace()
install_chat_logging(app)
