"""Original chat endpoint with observational logging only; no schema context hooks."""
from contextlib import asynccontextmanager
from pneuma_seeker.main import app,lifespan as upstream_lifespan
from backend.experiment_logging import init_db
from backend.conversation_logging import install_chat_logging,router
from backend.experiment_trace import install_execution_trace,install_prompt_trace
@asynccontextmanager
async def lifespan(application):
    async with upstream_lifespan(application):
        init_db()
        yield
app.router.lifespan_context=lifespan
app.include_router(router,prefix='/api')
install_execution_trace()
install_prompt_trace()
install_chat_logging(app)
