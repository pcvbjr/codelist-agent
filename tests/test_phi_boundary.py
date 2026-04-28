"""Fail the build if any file that imports `anthropic` also imports MIMIC data."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIMIC_MARKERS = [
    "code.data.mimic",
    "from code.data.mimic",
    "from code.data import mimic",
]


def test_no_file_imports_both_anthropic_and_mimic():
    violations = []
    for py_file in (ROOT / "code").rglob("*.py"):
        source = py_file.read_text()
        if "import anthropic" not in source and "from anthropic" not in source:
            continue
        for marker in MIMIC_MARKERS:
            if marker in source:
                violations.append(str(py_file.relative_to(ROOT)))
                break
    assert not violations, f"PHI boundary violated: {violations}"
