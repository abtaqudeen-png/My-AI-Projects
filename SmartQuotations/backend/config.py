
from pathlib import Path
import os
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

SUPABASE_URL = (
    os.getenv("SUPABASE_URL")
    or os.getenv("VITE_SUPABASE_URL")
)

SUPABASE_PUBLISHABLE_KEY = (
    os.getenv("SUPABASE_PUBLISHABLE_KEY")
    or os.getenv("VITE_SUPABASE_PUBLISHABLE_KEY")
)

SUPABASE_SECRET_KEY = os.getenv("SUPABASE_SECRET_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
GOTENBERG_URL = os.getenv("GOTENBERG_URL", "http://localhost:3000")


def configuration_status():
    return {
        "supabase_url": bool(SUPABASE_URL),
        "supabase_publishable_key": bool(SUPABASE_PUBLISHABLE_KEY),
        "supabase_secret_key": bool(SUPABASE_SECRET_KEY),
        "groq_api_key": bool(GROQ_API_KEY),
        "gotenberg_url": bool(GOTENBERG_URL),
        "groq_model": GROQ_MODEL,
    }
