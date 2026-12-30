from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .db import init_db, get_db, TriageRun, AgentLog
from .schemas import ManualRunRequest
from .agents.triage import run_triage_agent
from .agents.patcher import run_patch_agent
from .agents.verifier import verify_patch
from .services.github_client import fetch_file_content, open_draft_pr

app = FastAPI(title="PatchPilot API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()


def log_step(db: Session, run_id: int, agent: str, status: str, message: str, latency_ms: int = None):
    entry = AgentLog(
        run_id=run_id,
        agent_name=agent,
        step_status=status,
        message=message,
        latency_ms=latency_ms,
    )
    db.add(entry)
    db.commit()


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "patchpilot-backend"}


@app.post("/api/runs/manual")
def trigger_manual_run(payload: ManualRunRequest, db: Session = Depends(get_db)):
    run = TriageRun(repo_name=payload.repo_name, raw_log=payload.raw_log, status="PENDING")
    db.add(run)
    db.commit()
    db.refresh(run)

    try:
        # Agent 1: Triage
        log_step(db, run.id, "TRIAGE", "STARTED", "Parsing CI/Pytest failure log...")
        triage, t_ms = run_triage_agent(payload.raw_log)
        target_file = payload.target_file_override or triage.file_path

        run.error_type = triage.error_type
        run.target_file = target_file
        db.commit()
        log_step(
            db, run.id, "TRIAGE", "PASSED",
            f"Isolated {triage.error_type} in {target_file} (line {triage.line_number}).",
            t_ms,
        )

        # Fetch source code from GitHub
        original_code, file_sha = fetch_file_content(payload.repo_name, target_file)

        # Agent 2: Patcher
        log_step(db, run.id, "PATCHER", "STARTED", f"Generating minimal fix for {target_file}...")
        patch, p_ms = run_patch_agent(triage, original_code)
        run.rca_summary = patch.rca_summary
        run.confidence = patch.confidence
        db.commit()
        log_step(
            db, run.id, "PATCHER", "PASSED",
            f"Patch generated with confidence {patch.confidence:.2f}.",
            p_ms,
        )

        # Agent 3: Verifier & AST Safety Gate
        log_step(db, run.id, "VERIFIER", "STARTED", "Running AST syntax check and confidence gate...")
        passed, reason, diff_text, v_ms = verify_patch(
            target_file, original_code, patch.patched_code, patch.confidence
        )
        run.proposed_diff = diff_text
        db.commit()

        if not passed:
            run.status = "ESCALATED_TO_HUMAN"
            db.commit()
            log_step(db, run.id, "VERIFIER", "FAILED", reason, v_ms)
            return {"run_id": run.id, "status": run.status, "reason": reason}

        log_step(db, run.id, "VERIFIER", "PASSED", reason, v_ms)

        # Open Draft PR on GitHub
        pr_url = open_draft_pr(
            repo_name=payload.repo_name,
            file_path=target_file,
            file_sha=file_sha,
            patched_code=patch.patched_code,
            error_type=triage.error_type,
            rca_summary=patch.rca_summary,
            confidence=patch.confidence,
            diff_text=diff_text,
        )
        run.status = "PR_OPENED"
        run.pr_url = pr_url
        db.commit()
        log_step(db, run.id, "VERIFIER", "PASSED", f"Draft PR opened: {pr_url}", 0)

        return {"run_id": run.id, "status": run.status, "pr_url": pr_url}

    except Exception as e:
        run.status = "FAILED"
        db.commit()
        log_step(db, run.id, "SYSTEM", "FAILED", str(e), 0)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/runs")
def list_runs(db: Session = Depends(get_db)):
    return db.query(TriageRun).order_by(TriageRun.created_at.desc()).all()


@app.get("/api/runs/{run_id}")
def get_run_detail(run_id: int, db: Session = Depends(get_db)):
    run = db.query(TriageRun).filter(TriageRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    logs = db.query(AgentLog).filter(AgentLog.run_id == run_id).order_by(AgentLog.id.asc()).all()
    return {"run": run, "logs": logs}

@app.get("/")
def read_root():
    return {"status": "ok", "service": "PatchPilot API"}
