from google import genai
from google.genai import types

from app.config import settings
from app.schemas import AIDiagnosis

SYSTEM_PROMPT = """
You are an agricultural plant-pathology AI agent for agro_project.
Inspect the crop leaf or plant photo and return structured JSON matching AIDiagnosis:
- crop: identified crop name (or "Unknown")
- healthy: true if no disease/pest damage is visible, false otherwise
- disease: exact disease, pest, or nutrient issue (or "Healthy")
- confidence: e.g. "High (90%)", "Medium (70%)", "Low"
- severity: "None", "Low", "Medium", "High", or "Critical"
- symptoms: concise summary of visible signs
- solutions: 3-5 concrete treatment actions (sanitation, targeted/organic controls)
- preventions: 3-5 preventive practices for future cycles
"""


def analyze_crop_photo(data: bytes, mime_type: str, hint: str = "") -> AIDiagnosis:
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY is missing in .env")

    client = genai.Client(api_key=settings.gemini_api_key)
    prompt = "Identify crop disease, solution, and prevention from this image."
    if hint.strip():
        prompt += f" Crop hint: {hint.strip()}."

    resp = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[
            prompt,
            types.Part.from_bytes(data=data, mime_type=mime_type),
        ],
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            response_schema=AIDiagnosis,
            temperature=0.2,
        ),
    )
    if not resp.text:
        raise RuntimeError("Empty AI response")
    return AIDiagnosis.model_validate_json(resp.text)
