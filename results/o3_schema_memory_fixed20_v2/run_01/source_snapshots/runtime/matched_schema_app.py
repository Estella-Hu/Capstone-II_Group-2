"""Original pinned application plus Schema Memory and observational evidence only."""
from contextlib import asynccontextmanager
from pneuma_seeker.main import app, lifespan as upstream_lifespan
from backend.schema_memory import init_db, router as storage_router
from backend.schema_chat import install_context_prompt, router as schema_router
from backend.schema_lifecycle import router as lifecycle_router
from backend.experiment_logging import init_db as init_audit
from backend.conversation_logging import install_chat_logging, router as logs_router
from backend.experiment_trace import install_execution_trace, install_prompt_trace

@asynccontextmanager
async def lifespan(application):
    async with upstream_lifespan(application):
        init_db()
        init_audit()
        yield

app.router.lifespan_context = lifespan
app.include_router(storage_router, prefix='/api')
app.include_router(schema_router, prefix='/api')
app.include_router(lifecycle_router, prefix='/api')
app.include_router(logs_router, prefix='/api')
install_context_prompt()
install_execution_trace()
install_prompt_trace()
install_chat_logging(app)
# Deliberately no grounded_response, model_compat, single_turn_policy or backend.app.
