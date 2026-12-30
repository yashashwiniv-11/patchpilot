import ast
import difflib
import time
from ..config import CONFIDENCE_THRESHOLD


def build_unified_diff(file_path: str, original_code: str, patched_code: str) -> str:
    diff = difflib.unified_diff(
        original_code.splitlines(keepends=True),
        patched_code.splitlines(keepends=True),
        fromfile=f"a/{file_path}",
        tofile=f"b/{file_path}",
    )
    return "".join(diff)


def verify_patch(file_path: str, original_code: str, patched_code: str, confidence: float) -> tuple[bool, str, str, int]:
    start = time.time()
    diff_text = build_unified_diff(file_path, original_code, patched_code)

    # Gate 1: Reject empty diff
    if not diff_text.strip():
        return False, "No code changes detected in proposed patch.", diff_text, int((time.time() - start) * 1000)

    # Gate 2: Hard Python AST syntax check
    try:
        ast.parse(patched_code)
    except SyntaxError as e:
        return False, f"AST syntax gate failed: {e}", diff_text, int((time.time() - start) * 1000)

    # Gate 3: Confidence threshold check
    if confidence < CONFIDENCE_THRESHOLD:
        return False, f"Confidence {confidence:.2f} below threshold {CONFIDENCE_THRESHOLD:.2f}. Escalating to human.", diff_text, int((time.time() - start) * 1000)

    return True, "AST syntax check passed and confidence threshold met.", diff_text, int((time.time() - start) * 1000)
