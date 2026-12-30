from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, Float, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from .config import DATABASE_URL

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class TriageRun(Base):
    __tablename__ = "triage_runs"

    id = Column(Integer, primary_key=True, index=True)
    repo_name = Column(String(255), nullable=False)
    commit_sha = Column(String(64), nullable=True)
    raw_log = Column(Text, nullable=False)
    status = Column(String(32), default="PENDING")  # PENDING, PR_OPENED, ESCALATED_TO_HUMAN, FAILED
    error_type = Column(String(100), nullable=True)
    target_file = Column(String(255), nullable=True)
    confidence = Column(Float, nullable=True)
    pr_url = Column(Text, nullable=True)
    rca_summary = Column(Text, nullable=True)
    proposed_diff = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    logs = relationship("AgentLog", back_populates="run", cascade="all, delete-orphan")


class AgentLog(Base):
    __tablename__ = "agent_logs"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(Integer, ForeignKey("triage_runs.id", ondelete="CASCADE"))
    agent_name = Column(String(50), nullable=False)   # TRIAGE, PATCHER, VERIFIER
    step_status = Column(String(32), nullable=False)  # STARTED, PASSED, FAILED
    message = Column(Text, nullable=False)
    latency_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    run = relationship("TriageRun", back_populates="logs")


def init_db():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
