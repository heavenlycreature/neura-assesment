import os
from urllib.parse import urlparse
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from tavily import TavilyClient

# Create a modular FastAPI router so Feature 2 stays separate from Feature 1
router = APIRouter(tags=["News Search"])


class NewsArticle(BaseModel):
    title: str
    summary: str
    source: str
    url: str
    published_date: str | None = None


class NewsSearchResponse(BaseModel):
    area: str
    total_results: int
    articles: list[NewsArticle]


def search_news(area: str, max_results: int = 5) -> list[NewsArticle]:
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        raise RuntimeError("TAVILY_API_KEY is not configured in .env")

    # Initialize the official Tavily SDK client
    tavily_client = TavilyClient(api_key=api_key)

    # Set topic="news" so Tavily focuses specifically on recent news articles
    response = tavily_client.search(
        query=area,
        topic="news",
        max_results=max_results,
    )

    # Format each raw Tavily result into a clean, consistent schema
    articles: list[NewsArticle] = []
    for item in response.get("results", []):
        url = item.get("url", "")
        # Extract the domain name from the URL as a clean source label 
        source = urlparse(url).netloc.replace("www.", "") or "unknown"

        articles.append(
            NewsArticle(
                title=item.get("title", "Untitled"),
                summary=item.get("content", ""),
                source=source,
                url=url,
                published_date=item.get("published_date"),
            )
        )

    return articles


@router.get("/news", response_model=NewsSearchResponse)
def get_news_endpoint(
    area: str = Query(
        default="AI developments",
        min_length=2,
        description="Configurable news area/topic (e.g., 'tech industry', 'AI developments')",
    ),
    max_results: int = Query(
        default=5,
        ge=1,
        le=10,
        description="Maximum number of news articles to return (1-10)",
    )):
    # reject whitespace only queries
    cleaned_area = area.strip()
    if not cleaned_area:
        raise HTTPException(status_code=400, detail="Search area cannot be empty.")

    try:
        articles = search_news(area=cleaned_area, max_results=max_results)
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Tavily news search failed: {e}")

    return NewsSearchResponse(
        area=cleaned_area,
        total_results=len(articles),
        articles=articles,
    )
