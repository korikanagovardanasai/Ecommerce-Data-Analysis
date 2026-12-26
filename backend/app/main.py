import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from app.config import get_settings
from app.database import init_db
from app.routers import health, customers, analytics, segments, products, recommendations, ml, agent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(
    title="E-Commerce AI Platform",
    description="AI/ML-powered Customer Intelligence & Personalized Recommendation Platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Compression for large JSON responses
app.add_middleware(GZipMiddleware, minimum_size=1000)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Exception handlers
@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": f"Internal server error: {str(exc)}"})

# Register routers
app.include_router(health.router, prefix="/api", tags=["Health"])
app.include_router(customers.router, prefix="/api", tags=["Customers"])
app.include_router(analytics.router, prefix="/api", tags=["Analytics"])
app.include_router(segments.router, prefix="/api", tags=["Segments"])
app.include_router(products.router, prefix="/api", tags=["Products"])
app.include_router(recommendations.router, prefix="/api", tags=["Recommendations"])
app.include_router(ml.router, prefix="/api", tags=["ML"])
app.include_router(agent.router, prefix="/api", tags=["Agent"])
