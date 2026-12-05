"""TEST ONLY: run a Python driver with the fake Gemini installed. Usage: run_fake.py DRIVER.py ARGS...

Installs the fake of every Gemini SDK present in this interpreter (google-genai for M0,
google-generativeai for N-core) and refuses to run if none is, so a test can never reach the provider.
"""
import importlib
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
installed = []
for name in ("fake_genai", "fake_generativeai"):
    try:
        importlib.import_module(name)
        installed.append(name)
    except ModuleNotFoundError as e:
        if not (e.name or "").startswith("google"):
            raise
if not installed:
    sys.exit("run_fake: no Gemini SDK found to fake")

driver = sys.argv[1]
sys.argv = [driver] + sys.argv[2:]
runpy.run_path(driver, run_name="__main__")
