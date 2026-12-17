from sqlalchemy import create_engine, Column, Integer, String, Boolean, Text, Float, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime, timezone
from .config import DATABASE_URL
connect_args={"check_same_thread":False} if DATABASE_URL.startswith("sqlite") else {}
engine=create_engine(DATABASE_URL, connect_args=connect_args, future=True)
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
