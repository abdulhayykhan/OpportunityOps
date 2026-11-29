"""CV PDF text extraction and structured profile parsing via Gemini."""

import re
import pymupdf
from google import genai
from google.genai import types
from app.config import get_settings
from app.models.schemas import CVProfile


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extract readable text from an uploaded PDF CV using PyMuPDF."""
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    pages = [page.get_text("text") for page in doc]
    doc.close()
    return "\n".join(pages).strip()


def _fallback_parse_cv(raw_text: str) -> CVProfile:
    """Deterministic fallback parser when LLM parsing is unavailable."""
    email_match = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", raw_text)
    gpa_match = re.search(r"(?:CGPA|GPA)\s*[:\-]?\s*([0-4]\.\d{1,2}(?:\s*/\s*4\.0)?)", raw_text, re.IGNORECASE)
    pct_match = re.search(r"(\d{2}(?:\.\d+)?%)", raw_text)
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    return CVProfile(
        name=lines[0][:60] if lines else "Pakistani Student",
        email=email_match.group(0) if email_match else "",
        gpa_or_percentage=(gpa_match.group(1) if gpa_match else (pct_match.group(1) if pct_match else "")),
        raw_text=raw_text[:6000],
    )


async def parse_cv_text(raw_text: str) -> CVProfile:
    """Parse raw CV text into a structured CVProfile using Gemini."""
    cleaned_text = raw_text.strip()[:8000]
    if not cleaned_text:
        raise ValueError("Uploaded CV contains no readable text.")

    settings = get_settings()
    try:
        client = genai.Client()
        response = await client.aio.models.generate_content(
            model=settings.gemini_model,
            contents=(
                "Extract a structured student CV profile from the following resume text. "
                "Preserve exact facts, metrics, Pakistani CGPA or percentage marks, university name, "
                "and real projects/internships without inventing anything.\n\n"
                f"{cleaned_text}"
            ),
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=CVProfile,
                temperature=0.1,
            ),
        )
        profile = CVProfile.model_validate_json(response.text)
        profile.raw_text = cleaned_text
        return profile
    except Exception:
        return _fallback_parse_cv(cleaned_text)


def get_sample_cv() -> CVProfile:
    """Return a realistic Pakistani CS student CV for instant 1-click demos."""
    raw = (
        "Ayesha Siddiqui | ayesha.siddiqui@nu.edu.pk | Lahore, Pakistan\n"
        "Education: BS Computer Science (7th Semester), FAST-NUCES Lahore | CGPA: 3.68/4.00\n"
        "FSc Pre-Engineering: 92% (BISE Lahore)\n"
        "Skills: Python, FastAPI, TensorFlow, PyTorch, SQL, React, Docker, Google Cloud\n"
        "Projects:\n"
        "- UrduSpeechAssist: Built an Urdu voice-to-text helper for visually impaired learners using Whisper and FastAPI (1st Runner-Up, Campus AI Hackathon).\n"
        "- FloodMap PK: Satellite waterlogging detector for rural Punjab using Sentinel-2 imagery and U-Net.\n"
        "Experience:\n"
        "- Backend & ML Intern, Lahore Tech Labs (Summer 2026): Built RAG document search pipelines reducing query latency by 35%.\n"
        "- Teaching Assistant (Data Structures & Algorithms), FAST-NUCES (2025-2026).\n"
        "Achievements: Dean's Honor List (3 semesters), PEEF Merit Scholarship recipient (2023).\n"
        "Target Roles: AI/ML Internship, Software Engineering Internship, Fully Funded MS Scholarships (Europe/USA/HEC)"
    )
    return CVProfile(
        name="Ayesha Siddiqui",
        email="ayesha.siddiqui@nu.edu.pk",
        location="Lahore, Pakistan",
        degree="BS Computer Science",
        university="FAST-NUCES Lahore",
        gpa_or_percentage="3.68 / 4.00 (FSc 92%)",
        semester_or_year="7th Semester (Graduating 2027)",
        skills=["Python", "FastAPI", "TensorFlow", "PyTorch", "SQL", "React", "Docker", "Google Cloud"],
        projects=[
            "UrduSpeechAssist: Urdu voice-to-text accessibility tool using Whisper + FastAPI (1st Runner-Up, Campus AI Hackathon)",
            "FloodMap PK: Rural Punjab flood/waterlogging segmentation using Sentinel-2 & U-Net",
        ],
        experiences=[
            "Backend & ML Intern at Lahore Tech Labs (Summer 2026): Built RAG search pipelines reducing query latency by 35%",
            "Teaching Assistant for Data Structures & Algorithms at FAST-NUCES (2025-2026)",
        ],
        achievements=[
            "Dean's Honor List (3 semesters)",
            "PEEF Merit Scholarship recipient (2023)",
        ],
        target_roles=["AI/ML Internship", "Software Engineering Internship", "Fully Funded MS Scholarship"],
        raw_text=raw,
    )
