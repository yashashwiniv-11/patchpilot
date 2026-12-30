from typing import Optional, Literal
from pydantic import BaseModel, Field


class TriageResult(BaseModel):
    file_path: str = Field(..., description="Relative path of the failing file, e.g., app/calculator.py")
    line_number: Optional[int] = Field(None, description="Line number where the error occurred")
    error_type: str = Field(..., description="Exception/error class, e.g., ZeroDivisionError, AssertionError")
    error_message: str = Field(..., description="Exact error message from the log")
    stack_snippet: str = Field(..., description="Relevant excerpt of the traceback")


class PatchResult(BaseModel):
    rca_summary: str = Field(..., description="Concise Root Cause Analysis explaining why it failed")
    patched_code: str = Field(..., description="Full corrected Python file content")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score from 0.0 to 1.0")


class ManualRunRequest(BaseModel):
    repo_name: str = Field(..., examples=["your-username/patchpilot-demo-target"])
    raw_log: str = Field(..., min_length=10)
    target_file_override: Optional[str] = None


class AgentLogOut(BaseModel):
    agent_name: str
    step_status: Literal["STARTED", "PASSED", "FAILED"]
    message: str
    latency_ms: Optional[int] = None


class TriageRunOut(BaseModel):
    id: int
    repo_name: str
    status: str
    error_type: Optional[str]
    target_file: Optional[str]
    confidence: Optional[float]
    pr_url: Optional[str]
    rca_summary: Optional[str]
    proposed_diff: Optional[str]
