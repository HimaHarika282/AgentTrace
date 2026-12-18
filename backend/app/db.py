from sqlalchemy import create_engine, Column, Integer, String, Boolean, Text, Float, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime, timezone
from .config import DATABASE_URL
from sqlalchemy.engine import make_url


def database_engine(url):
    parsed = make_url(url)
    if parsed.drivername in ("postgres", "postgresql", "postgresql+psycopg"):
        parsed = parsed.set(drivername="postgresql+psycopg")
        return create_engine(parsed, pool_pre_ping=True, pool_size=3, max_overflow=2,
                             connect_args={"connect_timeout": 15}, hide_parameters=True)
    args = {"check_same_thread": False} if parsed.drivername.startswith("sqlite") else {}
    return create_engine(parsed, connect_args=args, future=True)


engine = database_engine(DATABASE_URL)
SessionLocal=sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base=declarative_base()

class Workflow(Base):
    __tablename__="workflows"
    id=Column(Integer, primary_key=True)
    workflow_id=Column(String, unique=True, index=True)
    status=Column(String, default="running")
    memory_enabled=Column(Boolean, default=False)
    failure_injected=Column(Boolean, default=False)
    scenario=Column(String, default="refund_validation")
    created_at=Column(DateTime, default=lambda: datetime.now(timezone.utc))
    summary=Column(Text, default="")

class Execution(Base):
    __tablename__="executions"
    id=Column(Integer, primary_key=True)
    workflow_id=Column(String, index=True)
    agent_name=Column(String)
    sequence_no=Column(Integer)
    status=Column(String)
    input_json=Column(Text)
    output_json=Column(Text)
    recalled_json=Column(Text, default="[]")
    memory_used=Column(Boolean, default=False)
    error=Column(Text, default="")
    created_at=Column(DateTime, default=lambda: datetime.now(timezone.utc))

class Failure(Base):
    __tablename__="failures"
    id=Column(Integer, primary_key=True)
    failure_id=Column(String, unique=True, index=True)
    workflow_id=Column(String, index=True)
    origin_agent=Column(String)
    contributors=Column(Text)
    failure_type=Column(String)
    root_cause=Column(Text)
    evidence=Column(Text)
    corrective_lesson=Column(Text)
    confidence=Column(Float, default=0.0)
    validation_status=Column(String, default="pending")
    hindsight_retained=Column(Boolean, default=False)
    groq_used=Column(Boolean, default=False)
    reviewer_note=Column(Text, default="")


class EvaluationReport(Base):
    __tablename__ = "evaluation_reports"
    id = Column(Integer, primary_key=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    pairs = Column(Integer, nullable=False)
    recovered = Column(Integer, nullable=False)
    report = Column(Text, nullable=False)
