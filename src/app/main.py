from fastapi import FastAPI

from app.core.config import get_settings
from app.core.exception_handlers import register_exception_handlers
from app.core.logging import setup_logging
from app.assistant.router import router as assistant_router
from app.auth.router import router as auth_router
from app.users.router import router as users_router
from app.assignments.router import manager_router, router as assignments_router
from app.accounts.router import router as accounts_router
from app.transactions.router import router as transactions_router

settings = get_settings()
setup_logging()

app = FastAPI(
    title="FinCore",
    version="0.1.0",
    debug=settings.debug,
)

register_exception_handlers(app)
app.include_router(auth_router)
app.include_router(assistant_router)
app.include_router(users_router)
app.include_router(assignments_router)
app.include_router(manager_router)
app.include_router(accounts_router)
app.include_router(transactions_router)


@app.get("/health", tags=["Health"])
def health() -> dict[str, str]:
    return {"status": "ok"}