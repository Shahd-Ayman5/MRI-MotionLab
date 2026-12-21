"""Put the project root on sys.path so `import phantom` finds the package.

The Bloch scripts are run from inside this folder (`python run_static.py`), so
the project root - which holds the `phantom` and `motion` packages - is not on
the import path. Import this module before importing either of them.
"""
import sys
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parent.parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
