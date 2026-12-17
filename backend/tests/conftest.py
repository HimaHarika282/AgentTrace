import os
from tempfile import TemporaryDirectory

# Set before app imports so tests never write to the configured ledger or cloud.
storage = TemporaryDirectory()
os.environ.update(DATABASE_URL="sqlite:///" + storage.name.replace(chr(92), "/") + "/tests.db",
                  GROQ_API_KEY="", HINDSIGHT_API_KEY="")
os.environ.pop("AGENTTRACE_PASSWORD", None)
os.environ.pop("RENDER", None)
from app.db import Base, engine

Base.metadata.create_all(engine)


def pytest_sessionfinish(session, exitstatus):
    engine.dispose()
    storage.cleanup()
