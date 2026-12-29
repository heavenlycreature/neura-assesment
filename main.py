from dotenv import load_dotenv
from fastapi import FastAPI

# Load environment variables from .env before importing service routers
load_dotenv()

from cv_summary import router as cv_router
from news_service import router as news_router

app = FastAPI(title="Neuram Assessment API")


@app.get("/health", tags=["System"])
def health():
    """Health-check endpoint for cloud deployments."""
    return {"status": "ok"}


# Register feature routers
app.include_router(cv_router)
app.include_router(news_router)
