# Neuram Assessment API — CV Summarization & News Search

A deployable **FastAPI** service providing two AI-powered features in one modular, containerized API:

1. **Feature 1 — CV PDF Summarization (`POST /summarize/cv`)**: Accepts PDF CV/Resume uploads, extracts text in memory using `pypdf`, and summarizes **Name**, **Location**, and **Work Experience Summary** as structured JSON via **OpenRouter**.
2. **Feature 2 — Tavily News Search (`GET /news`)**: Searches recent news articles in any configurable topic/area (e.g., `AI developments`, `tech industry`) via the official **Tavily** SDK and returns cleanly formatted results.

---

## Project Structure

```text
neuram-assesment/
├── main.py             # FastAPI app entrypoint (/health + registers feature routers)
├── cv_summary.py       # Feature 1: PDF text extraction (pypdf) + OpenRouter LLM summarization
├── news_service.py     # Feature 2: Configurable news search via Tavily API
├── requirements.txt    # Python dependencies
├── Dockerfile          # Container image definition for deployment
├── .env.example        # Environment variable template
├── .gitignore          # Excludes .env, .venv, and Python cache files
└── README.md           # Documentation
```

---

## How It Works

### Feature 1: PDF Processing & LLM Summarization (`cv_summary.py`)
1. **Upload & Validation**: `POST /summarize/cv` accepts a `multipart/form-data` upload (`file`) and verifies the `.pdf` extension.
2. **In-Memory PDF Extraction**: Raw bytes are wrapped in `io.BytesIO` and parsed page-by-page with `pypdf.PdfReader` (no temporary files written to disk). Empty or image-only PDFs return `422 Unprocessable Entity`.
3. **LLM Summarization (OpenRouter)**: Extracted text (capped at 15,000 characters) is sent to OpenRouter via the official `openai` Python SDK (`base_url="https://openrouter.ai/api/v1"`) with low `temperature=0.1` for factual consistency.
4. **Structured JSON Parsing & Validation**: A regex safely extracts the JSON block even if a model wraps it in markdown fences, and **Pydantic** (`CVSummary`) validates the exact schema (`name`, `location`, `work_experience_summary`).

### Feature 2: Tavily News Search (`news_service.py`)
1. **Configurable Input**: `GET /news` accepts `area` (default: `"AI developments"`) and `max_results` (`1`–`10`, default: `5`) validated with FastAPI `Query`.
2. **News Retrieval**: Calls Tavily's official `TavilyClient.search(..., topic="news")` to focus specifically on recent news articles.
3. **Structured Formatting**: Extracts the clean domain name from each article URL using `urllib.parse.urlparse` as `source` and returns a validated `NewsSearchResponse` containing `title`, `summary`, `source`, `url`, and `published_date`.

---

## Setup & Installation

### 1. Configure Environment Variables
Copy `.env.example` to `.env` and fill in your free API keys:

```bash
cp .env.example .env
```

```env
OPENROUTER_API_KEY=your_openrouter_api_key_here
OPENROUTER_MODEL=openrouter/free
TAVILY_API_KEY=your_tavily_api_key_here
```

- Get a free **OpenRouter** key: https://openrouter.ai/keys
- Get a free **Tavily** key: https://tavily.com/

### 2. Run Locally (Python)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

uvicorn main:app --reload --port 8000
```

Interactive Swagger UI is automatically available at:
- **`http://127.0.0.1:8000/docs`**

### 3. Run with Docker

```bash
docker build -t neuram-api .
docker run --env-file .env -p 8000:8000 neuram-api
```

---

## API Reference

### 1. Health Check
`GET /health`

```json
{
  "status": "ok"
}
```

### 2. Summarize CV PDF (Feature 1)
`POST /summarize/cv` (`multipart/form-data`, field name: `file`)

**cURL Example:**
```bash
curl -X POST "http://127.0.0.1:8000/summarize/cv" \
  -F "file=@/path/to/resume.pdf"
```

**Postman:**
- Method: `POST`, URL: `http://127.0.0.1:8000/summarize/cv`
- Body → `form-data` → Key: `file` (change type from `Text` to `File`) → select `.pdf` file.

**Example Response (`200 OK`):**
```json
{
  "name": "Jane Doe",
  "location": "Jakarta, Indonesia",
  "work_experience_summary": "Software and AI engineer with experience building Python REST APIs, deploying machine learning models with Docker, and integrating LLM workflows."
}
```

### 3. Search News by Area (Feature 2)
`GET /news?area=<topic>&max_results=<1-10>`

**cURL Example:**
```bash
curl "http://127.0.0.1:8000/news?area=AI%20developments&max_results=3"
```

**Example Response (`200 OK`):**
```json
{
  "area": "AI developments",
  "total_results": 2,
  "articles": [
    {
      "title": "Latest Breakthroughs in Enterprise Generative AI",
      "summary": "Brief summary of the article content returned by Tavily...",
      "source": "techcrunch.com",
      "url": "https://techcrunch.com/...",
      "published_date": "2026-12-28"
    }
  ]
}
```

---

## Error Handling

| HTTP Status | Meaning |
| :--- | :--- |
| `400 Bad Request` | Non-PDF upload, corrupted PDF file, or blank search query |
| `422 Unprocessable Entity` | PDF contains no selectable text (e.g., scanned image without OCR) or invalid query parameter |
| `500 Internal Server Error` | Missing API key configuration (`TAVILY_API_KEY`) |
| `502 Bad Gateway` | Upstream OpenRouter or Tavily API failure / invalid LLM JSON response |
