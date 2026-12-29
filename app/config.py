from pathlib import Path
import os

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("RECRUIT_DB", str(ROOT / "data" / "workflows.sqlite3")))
OLLAMA_MODEL = os.environ.get("RECRUIT_OLLAMA_MODEL", "llama3.2:3b")
OLLAMA_URL = os.environ.get("RECRUIT_OLLAMA_URL", "http://127.0.0.1:11434")
MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_TEXT_CHARS = 80_000
MAX_JD_CHARS = 20_000
# The project is local-only. Prevent inherited tracing settings from transmitting state.
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
os.environ["LANGCHAIN_TRACING"] = "false"
