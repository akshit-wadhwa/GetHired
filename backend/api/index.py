import sys
from pathlib import Path

# Ensure backend root is on sys.path for Vercel Python runtime
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.main import app  # noqa: E402, F401
