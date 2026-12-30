from datetime import datetime
from github import Github
from ..config import GITHUB_TOKEN


def get_github_client() -> Github:
    if not GITHUB_TOKEN:
        raise ValueError("GITHUB_TOKEN is not set in .env")
    return Github(GITHUB_TOKEN)


def fetch_file_content(repo_name: str, file_path: str) -> tuple[str, str]:
    """Returns (file_text, sha) from the repository's default branch."""
    gh = get_github_client()
    repo = gh.get_repo(repo_name)
    content = repo.get_contents(file_path, ref=repo.default_branch)
    return content.decoded_content.decode("utf-8"), content.sha


def open_draft_pr(
    repo_name: str,
    file_path: str,
    file_sha: str,
    patched_code: str,
    error_type: str,
    rca_summary: str,
    confidence: float,
    diff_text: str,
) -> str:
    """Creates a new branch, commits the verified patch, and opens a Draft PR."""
    gh = get_github_client()
    repo = gh.get_repo(repo_name)
    base_branch = repo.default_branch
    base_ref = repo.get_git_ref(f"heads/{base_branch}")

    timestamp = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    branch_name = f"patchpilot/fix-{timestamp}"

    # 1. Create branch
    repo.create_git_ref(ref=f"refs/heads/{branch_name}", sha=base_ref.object.sha)

    # 2. Commit patched file to the new branch
    commit_msg = f"fix: PatchPilot automated fix for {error_type}"
    repo.update_file(
        path=file_path,
        message=commit_msg,
        content=patched_code,
        sha=file_sha,
        branch=branch_name,
    )

    # 3. Open Draft PR with glass-box RCA body
    fences = "```"
    pr_body = f"""## PatchPilot Automated Root Cause Analysis

- **Detected Error:** `{error_type}`
- **Target File:** `{file_path}`
- **Confidence Score:** `{confidence:.2f}`
- **Safety Gate:** `PASSED` (AST syntax check verified)

### Root Cause Summary
{rca_summary}

### Proposed Diff
{fences}diff
{diff_text}
{fences}

> **Note:** This is a **Draft PR** opened by PatchPilot. A human engineer must review and approve before merging.
"""
    pr = repo.create_pull(
        title=f"[PatchPilot] Fix {error_type} in {file_path}",
        body=pr_body,
        head=branch_name,
        base=base_branch,
        draft=True,
    )
    return pr.html_url
