import pytest

from code.autoresearch.loop import run_autoresearch


@pytest.mark.slow
@pytest.mark.claude
def test_run_autoresearch_diabetes_produces_summary():
    summary = run_autoresearch(
        concept_key="diabetes",
        medical_intent="Type 2 diabetes mellitus in adult inpatients",
        label_col="has_diabetes",
    )
    assert summary.test_f1 > 0.0
    assert len(summary.iterations) >= 1
    assert summary.final_patterns
