"""FastAPI application entry point.

- CORS for frontend
- Basic Auth for dashboard gating
- Lifespan: connect DB + Redis, verify pgvector
"""

import logging
import secrets
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from app.config import settings
from app.routers import health, knowledge, icp, leads
from app.db import init_db
from app.services.scheduler import start_scheduler
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address, default_limits=["200/minute"])

# ── Logging ─────────────────────────────────────────────────────────────
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger("salespilot")


# ── Lifespan ────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown hooks."""
    logger.info("""\n
 ╔══════════════════════════════════════════╗
 ║       SalesPilot — Autonomous AI SDR     ║
 ║  🔁 RAG → ICP → Discover → Filter →    ║
 ║     Research → Qualify → Outreach →     ║
 ║     Follow-up → Meetings → WhatsApp     ║
 ╚══════════════════════════════════════════╝""")
    logger.info("Demo mode: %s", settings.is_demo_mode)

    # Verify DB connectivity
    from app.db import engine

    async with engine.begin() as conn:
        result = await conn.execute(
            __import__("sqlalchemy").text("SELECT 1")
        )
        result.scalar()
        logger.info("✓ Postgres connected")

        # Verify pgvector extension
        ext = await conn.execute(
            __import__("sqlalchemy").text(
                "SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'vector')"
            )
        )
        has_pgvector = ext.scalar()
        if has_pgvector:
            logger.info("✓ pgvector extension loaded")
        else:
            logger.warning("⚠ pgvector extension NOT found — RAG will fail")

    # Verify Redis connectivity
    import redis.asyncio as aioredis

    redis_client = aioredis.from_url(settings.redis_url)
    try:
        await redis_client.ping()
        logger.info("✓ Redis connected")
        app.state.redis = redis_client
    except Exception:
        logger.warning("⚠ Redis not available — short-term memory disabled")
        app.state.redis = None

    app.state.has_pgvector = has_pgvector

    # Start the follow-up scheduler
    start_scheduler()
    logger.info("✓ APScheduler started")

    yield

    # Shutdown
    if app.state.redis:
        await app.state.redis.close()
    await engine.dispose()
    logger.info("SalesPilot shut down.")


# ── App ─────────────────────────────────────────────────────────────────
app = FastAPI(
    title="SalesPilot",
    version="0.1.0",
    description="Autonomous AI Sales Agent — API",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

# Rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS — allow frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://frontend:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Basic Auth ──────────────────────────────────────────────────────────
security = HTTPBasic()


async def verify_auth(
    credentials: HTTPBasicCredentials = Depends(security),
) -> str:
    """Verify dashboard login credentials. Returns the username."""
    correct_username = secrets.compare_digest(
        credentials.username, settings.admin_username
    )
    correct_password = secrets.compare_digest(
        credentials.password, settings.admin_password
    )
    if not (correct_username and correct_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username


# ── Routers ─────────────────────────────────────────────────────────────
app.include_router(health.router, tags=["system"])
app.include_router(knowledge.router)
app.include_router(icp.router)
app.include_router(leads.router)
