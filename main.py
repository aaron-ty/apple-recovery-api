from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from src.core.config import config
from src.core.logging import setup_logging
from src.api.v1.endpoints.search import router as search_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info("Apple Recovery Service starting...")
    yield
    # Shutdown
    logger.info("Apple Recovery Service shutting down...")

app = FastAPI(
    title="Apple Recovery Service",
    description="The Apple Recovery Service allows you to programmatically check Apple ID account information by leveraging Apple's official account recovery flow.",
    version=config.VERSION_NO,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

prefix_value = f"/api/{config.VERSION_NO_VALUE}"
# Include routers
app.include_router(search_router, prefix=prefix_value, tags=["search"])

@app.get("/")
async def root():
    return {
        "service": config.SERVICE_NAME, 
        "version": config.VERSION_NO,
        "status": "running",
        "docs": "/docs",
        "health": "/health",
        "endpoints": {
            "search" : f"{config.BASE_URL}{prefix_value}/search"
            }
        }

@app.get("/health")
async def health_check():
    from datetime import datetime
    return {
        "status": "healthy", 
        "service": config.SERVICE_NAME,
        "timestamp": int(datetime.now().timestamp())
    }

# Exception handlers for legacy compatibility
@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logging.error(f"Unhandled exception: {exc}")
    return HTTPException(status_code=500, detail=str(exc))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app", 
        host="0.0.0.0", 
        port=8000, 
        reload=config.DEBUG
    )