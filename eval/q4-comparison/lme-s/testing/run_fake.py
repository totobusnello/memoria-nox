"""TEST ONLY: run a Python driver with the fake Gemini installed. Usage: run_fake.py DRIVER.py ARGS..."""
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fake_genai  # noqa: E402,F401

driver = sys.argv[1]
sys.argv = [driver] + sys.argv[2:]
runpy.run_path(driver, run_name="__main__")
