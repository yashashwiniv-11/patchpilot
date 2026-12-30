import time
from google import genai
from google.genai import types
from ..config import GEMINI_API_KEY
from ..schemas import TriageResult

client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None


def run_triage_agent(raw_log: str) -> tuple[TriageResult, int]:
    start = time.time()
    prompt = f"""
You are a CI/CD Log Triage Agent for Python/Pytest repositories.
Analyze the failing log below and extract the exact root failing file, line number, error type, error message, and relevant stack snippet.
Ignore test runner noise and focus on the application source file that caused the failure.

LOG:
{raw_log}
"""
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=TriageResult,
            temperature=0.1,
        ),
    )
    latency_ms = int((time.time() - start) * 1000)
    return TriageResult.model_validate_json(response.text), latency_ms
