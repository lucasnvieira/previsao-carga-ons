"""Os scripts de src/ importam uns aos outros pelo nome (from config import ...)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
