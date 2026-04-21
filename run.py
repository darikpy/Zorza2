from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.core.authorisation import RedirectException, redirect_exception_handler
from app.core.config import Uvicorn, limiter, Main
from app.db import engine, init_sqlalchemy
from setup import setup_admin_application, setup_public_application, add_middleware, setup_db, setup_scheduler

BASE_DIR = Path(__file__).resolve()

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_sqlalchemy()
    await setup_db()
    setup_scheduler()

    yield

    await engine.dispose()


app = FastAPI(
    title="Public API",
    docs_url="/docs",
    openapi_url="/openapi.json",
    lifespan=lifespan
)

admin_app = FastAPI(
    title="Admin API",
    docs_url=None,
    openapi_url=None,
    redoc_url=None
)

setup_public_application(app)
setup_admin_application(admin_app)

add_middleware(app)

app.state.limiter = limiter
app.add_middleware(SlowAPIMiddleware)

app.mount("/", admin_app)

admin_app.add_exception_handler(RedirectException, redirect_exception_handler)

app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

def main(host=None, port=None, workers=None):
    if not Main.SECRET_KEY:
        raise ValueError("SECRET_KEY must be set in the configuration for security purposes. \nCreate .env file with SECRET_KEY=your_secret")
    
    host = host or Uvicorn.HOST
    port = port or Uvicorn.PORT
    workers = workers or Uvicorn.WORKERS
    # Run migrations synchronously before the async event loop starts —
    command.upgrade(Config("alembic.ini"), "head")

    uvicorn.run(
        "run:app",
        host=host,
        port=port,
        workers=workers,
        log_level="info",
    )


if __name__ == "__main__":
    main()