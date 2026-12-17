import os
from dotenv import load_dotenv
load_dotenv()
GROQ_API_KEY=os.getenv("GROQ_API_KEY","").strip()
GROQ_MODEL=os.getenv("GROQ_MODEL","openai/gpt-oss-120b")
HINDSIGHT_API_KEY=os.getenv("HINDSIGHT_API_KEY","").strip()
HINDSIGHT_BASE_URL=os.getenv("HINDSIGHT_BASE_URL","https://api.hindsight.vectorize.io").rstrip("/")
HINDSIGHT_BANK_ID=os.getenv("HINDSIGHT_BANK_ID","agenttrace-fleet")
DATABASE_URL=os.getenv("DATABASE_URL","sqlite:///./agenttrace.db")
