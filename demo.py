#!/usr/bin/env python3
"""Agentic DV demo CLI; defaults offline, live Gemini requires explicit authorization."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "vendor/framework/src"))
from ucie_demo.runner import main

if __name__ == "__main__":
    raise SystemExit(main())
