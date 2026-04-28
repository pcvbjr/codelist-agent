import pandas as pd

from code.data.scorer import score_patterns


def _fake_notes():
    return pd.DataFrame([
        {"hadm_id": 1, "text": "pt with diabetes mellitus type 2", "has_diabetes": 1},
        {"hadm_id": 2, "text": "admitted for AFib, rate controlled", "has_diabetes": 0},
        {"hadm_id": 3, "text": "no relevant conditions", "has_diabetes": 0},
        {"hadm_id": 4, "text": "history of DM2", "has_diabetes": 1},
    ])


def test_score_patterns_exact_counts():
    result = score_patterns(
        patterns=[r"\bdiabetes\b", r"\bDM2\b"],
        notes=_fake_notes(),
        label_col="has_diabetes",
    )
    assert result.true_positive == 2
    assert result.false_positive == 0
    assert result.false_negative == 0
    assert result.precision == 1.0
    assert result.recall == 1.0
    assert result.f1 == 1.0


def test_score_patterns_handles_bad_regex_gracefully():
    result = score_patterns(
        patterns=["[unclosed", r"\bdiabetes\b"],
        notes=_fake_notes(),
        label_col="has_diabetes",
    )
    assert result.skipped_patterns == ["[unclosed"]
    assert result.true_positive == 1


def test_score_patterns_empty_returns_all_negative_predictions():
    result = score_patterns(patterns=[], notes=_fake_notes(), label_col="has_diabetes")
    assert result.predictions == [0, 0, 0, 0]
    assert result.precision == 0.0
