import os
import sys
from pathlib import Path

os.environ.setdefault("TTS_ENGINE", "mock")
os.environ.setdefault("TTS_SERVICE_TOKEN", "test-token-0123456789abcdef0123456789abcdef")
os.environ.setdefault("ENV", "development")

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
