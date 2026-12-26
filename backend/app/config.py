"""
Centralized config loading. Reads a .env file (if present) once, at import
time — every other module just imports the constants below or reads
os.environ directly, without needing to think about *when* .env gets loaded.
"""

import os
from dotenv import load_dotenv

load_dotenv(override=True)

JUDGE_MODEL = os.getenv("JUDGE_MODEL", "groq/openai/gpt-oss-20b")
REMEDIATION_MODEL = os.getenv("REMEDIATION_MODEL", JUDGE_MODEL)
EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "all-MiniLM-L6-v2")
USE_JUDGE_DEFAULT = os.getenv("USE_JUDGE_DEFAULT", "true").lower() == "true"

_default_origins = "http://localhost:5173,http://127.0.0.1:5173"
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", _default_origins).split(",")
    if origin.strip()
]


# Render sets RENDER=true. Deployed servers require a key and refuse private targets.
DEPLOYED = os.getenv("RENDER", "").lower() == "true"
LOGIN_API_KEY = os.getenv("LOGIN_API_KEY", "")
ALLOW_PRIVATE_TARGETS = (
    os.getenv("ALLOW_PRIVATE_TARGETS", "false" if DEPLOYED else "true").lower() == "true"
)
# postgresql://... for hosted Postgres; empty means local SQLite.
DATABASE_URL = os.getenv("DATABASE_URL", "")