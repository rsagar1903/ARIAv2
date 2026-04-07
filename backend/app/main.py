"""
ARIA v2 - Main FastAPI Application
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.endpoints import auth, admin, query , feedback , escalation

# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",  # Vite dev server
        "http://localhost:3000",  # Production frontend
        "*"  # Allow all in development
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """Startup event"""
    print("=" * 50)
    print(f"🚀 {settings.APP_NAME} v{settings.VERSION}")
    print(f"📍 Environment: {settings.ENVIRONMENT}")
    print(f"🔧 Debug: {settings.DEBUG}")
    print(f"🗄️  Database: {settings.DATABASE_URL.split('@')[1] if '@' in settings.DATABASE_URL else 'Not configured'}")
    print("=" * 50)


@app.on_event("shutdown")
async def shutdown_event():
    """Shutdown event"""
    print("👋 Shutting down...")


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
        "debug": settings.DEBUG
    }


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "ARIA v2 API",
        "version": settings.VERSION,
        "docs": "/api/docs",
        "health": "/health",
        "endpoints": {
            "auth": "/api/auth",
            "feedback": "/api/feedback",
            "query": "/api/query", #Changed theese two endpoints to match the new structure i might change it later
            "escalation": "/api/escalation"
        }
    }


# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(admin.router, prefix="/api/admin", tags=["Admin - User Management"])
app.include_router(query.router, prefix="/api/query", tags=["Query & Search"])
app.include_router(feedback.router, prefix="/api/feedback", tags=["Feedback & Learning"])
app.include_router(escalation.router, prefix="/api/escalation", tags=["Escalation Management"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
