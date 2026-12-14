from __future__ import annotations
import sys
from pathlib import Path


def resource_path(*parts: str) -> Path:
    base = getattr(sys, "_MEIPASS", None)
    root = Path(base) if base else Path(__file__).resolve().parents[1]
    return root.joinpath(*parts)


DATA_FILE = resource_path("data", "student_dropout_risk_2026.csv")
