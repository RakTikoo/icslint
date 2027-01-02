"""Generate expected checker results (CPython) for the web parity run.

Usage: python3 tools/web_parity_expected.py > /tmp/icslint-expected.json
The Node script tools/web_parity.mjs runs the same files through the
browser package (docs/py/, via Pyodide) and compares exactly.
"""
import glob
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from icslint.core import lint_bytes  # noqa: E402

files = sorted(
    glob.glob("tests/fixtures/**/*.ics", recursive=True)
    + glob.glob("examples/*.ics")
)
out = []
for name in files:
    data = Path(name).read_bytes()
    findings = sorted(lint_bytes(data, name), key=lambda f: f.sort_key())
    out.append({
        "file": name,
        "findings": [[f.line, f.rule, f.severity, f.component, f.message, f.source]
                     for f in findings],
    })
print(json.dumps(out))
