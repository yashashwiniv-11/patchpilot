import time
from google import genai
from google.genai import types
from ..config import GEMINI_API_KEY
from ..schemas import TriageResult, PatchResult

client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None


def run_patch_agent(triage: TriageResult, original_code: str) -> tuple[PatchResult, int]:
    start = time.time()
    prompt = f"""
You are a senior Python Patch Agent.
Given the triage diagnosis and the full original Python file, produce:
1. A concise Root Cause Analysis (rca_summary).
2. The complete corrected Python file (patched_code) with a MINIMAL diff—do not rewrite unrelated code.
3. A confidence score between 0.0 and 1.0. If the fix is ambiguous or requires external config, give < 0.75.

TRIAGE:
- File: {triage.file_path}
- Line: {triage.line_number}
- Error: {triage.error_type}: {triage.error_message}
- Snippet: {triage.stack_snippet}

ORIGINAL FILE ({triage.file_path}):
{original_code}
"""
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=PatchResult,
            temperature=0.1,
        ),
    )
    latency_ms = int((time.time() - start) * 1000)
    return PatchResult.model_validate_json(response.text), latency_ms
