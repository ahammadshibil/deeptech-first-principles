"""Compatibility path for older scripts. The only reviewer is Deeptech First Principles."""

import runpy
from pathlib import Path

script = Path(__file__).resolve().parents[2] / "deeptech-first-principles" / "scripts" / "review.py"
if __name__ == "__main__":
    runpy.run_path(str(script), run_name="__main__")
else:
    globals().update({k: v for k, v in runpy.run_path(str(script)).items() if not k.startswith("_")})
