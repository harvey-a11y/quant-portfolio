"""Make the repo root and the options project importable in tests."""

import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
for p in (ROOT, os.path.join(ROOT, "projects", "04_options_pricing_tool")):
    if p not in sys.path:
        sys.path.insert(0, p)
