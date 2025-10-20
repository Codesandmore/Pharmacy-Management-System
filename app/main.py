from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import logging
import sys
from contextlib import asynccontextmanager

from app.config import settings
from app.db import create_db_and_tables
from app.api import auth_router, locations_router, inventory_router
from app.api.web import router as web_router

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s' if settings.log_format != "json" 
           else '{"timestamp": "%(asctime)s", "logger": "%(name)s", "level": "%(levelname)s", "message": "%(message)s"}',
    stream=sys.stdout
)

logger = logging.getLogger("pharmacy-pms")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    try:
        # Startup
        logger.info("Starting Pharmacy PMS Lite...")
        
        # Create database tables
        create_db_and_tables()
        logger.info("Database tables created/verified")
        
        yield
    except Exception as e:
        logger.error(f"Startup error: {str(e)}", exc_info=True)
        raise
    finally:
        # Shutdown
        logger.info("Shutting down Pharmacy PMS Lite...")


# Create FastAPI app
app = FastAPI(
    title="Pharmacy PMS Lite",
    description="Lightweight Pharmacy Management System with flexible location encoding",
    version="0.1.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(web_router)
app.include_router(auth_router)
app.include_router(locations_router)
app.include_router(inventory_router)

# Mount static files
app.mount("/static", StaticFiles(directory="app/web/static"), name="static")

# Templates
templates = Jinja2Templates(directory="app/web/templates")


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Pharmacy PMS Lite API",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/inventory/health"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "pharmacy-pms-lite",
        "version": "0.1.0"
    }


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return templates.TemplateResponse(
        "errors/500.html", 
        {
            "request": request,
            "error": str(exc)
        }, 
        status_code=500
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )