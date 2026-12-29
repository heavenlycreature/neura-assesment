import io
import json
import os
import re
from dotenv import load_dotenv
from fastapi import APIRouter, File, HTTPException, UploadFile
from openai import OpenAI
from pydantic import BaseModel
from pypdf import PdfReader

# load env files
load_dotenv()

router = APIRouter(tags=["CV Summarization"])


client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
)
MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/free")


# extract information
class CVSummary(BaseModel):
    name: str | None = None
    location: str | None = None
    work_experience_summary: str


def extract_pdf_text(pdf_bytes: bytes) -> str:
    # Use BytesIO so we read the PDF directly in memory without saving temp files
    reader = PdfReader(io.BytesIO(pdf_bytes))
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    return text.strip()


def summarize_cv(cv_text: str) -> CVSummary:
    prompt = (
        "Extract the candidate's info from this CV and return ONLY valid JSON "
        'with keys: "name", "location", and "work_experience_summary".\n\n'
        f"CV:\n{cv_text[:15000]}"
    )

    response = client.chat.completions.create(
        model=MODEL,
        temperature=0.1,  # Low temperature keeps extraction factual and consistent
        messages=[{"role": "user", "content": prompt}],
    )

    # Extract JSON safely in case
    raw = response.choices[0].message.content or ""
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        raise ValueError("LLM did not return valid JSON")

    data = json.loads(match.group(0))
    return CVSummary(**data)  # Validate fields with Pydantic


@router.post("/summarize/cv", response_model=CVSummary)
async def summarize_cv_endpoint(file: UploadFile = File(...)):
    # Only allow PDF files
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a PDF file.")

    # Read file & extract text
    try:
        pdf_bytes = await file.read()
        cv_text = extract_pdf_text(pdf_bytes)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read PDF: {e}")

    if not cv_text:
        raise HTTPException(status_code=422, detail="No text found in PDF.")

    # Summarize with OpenRouter LLM
    try:
        return summarize_cv(cv_text)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"LLM summarization failed: {e}")
