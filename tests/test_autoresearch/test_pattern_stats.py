import pandas as pd

from code.autoresearch.pattern_stats import build_stats
from code.data.mimic import load_test, sample_notes
from code.data.scorer import score_patterns


def _fake_notes():
    return pd.DataFrame([
        {"hadm_id": 1, "text": "diabetes mellitus type 2", "has_diabetes": 1},
        {"hadm_id": 2, "text": "admission to floor", "has_diabetes": 0},
        {"hadm_id": 3, "text": "no diabetes", "has_diabetes": 0},
        {"hadm_id": 4, "text": "history of DM", "has_diabetes": 1},
    ])


def test_stats_never_contain_patient_text():
    notes = _fake_notes()
    scored = score_patterns(
        patterns=[r"\bdiabetes\b", r"\bDM\b"],
        notes=notes,
        label_col="has_diabetes",
    )
    stats = build_stats(
        patterns=[r"\bdiabetes\b", r"\bDM\b"],
        score=scored,
        notes=notes,
        medical_intent="T2DM",
    )
    dumped = stats.to_json()
    for note_text in notes["text"]:
        assert note_text not in dumped


def test_stats_compute_hit_rates():
    notes = _fake_notes()
    scored = score_patterns(
        patterns=[r"\bdiabetes\b"],
        notes=notes,
        label_col="has_diabetes",
    )
    stats = build_stats([r"\bdiabetes\b"], scored, notes, "T2DM")
    p = stats.per_pattern[0]
    # diabetes matches note 0 (pos), 2 (neg), and 3 has 'DM' not 'diabetes'
    assert p.tp_count == 1
    assert p.fp_count == 1
    assert p.hit_rate_overall == 0.5
    assert p.hit_rate_pos == 0.5  # 1 of 2 positives
    assert p.hit_rate_neg == 0.5  # 1 of 2 negatives


def test_stats_unique_counts_for_two_patterns():
    notes = _fake_notes()
    scored = score_patterns(
        patterns=[r"\bdiabetes\b", r"\bDM\b"],
        notes=notes,
        label_col="has_diabetes",
    )
    stats = build_stats([r"\bdiabetes\b", r"\bDM\b"], scored, notes, "T2DM")
    by_pattern = {p.pattern: p for p in stats.per_pattern}
    # `diabetes` uniquely catches note 0; `DM` uniquely catches note 3.
    assert by_pattern[r"\bdiabetes\b"].unique_true_positives == 1
    assert by_pattern[r"\bDM\b"].unique_true_positives == 1


def test_stats_leave_one_out_recall():
    notes = _fake_notes()
    scored = score_patterns(
        patterns=[r"\bdiabetes\b", r"\bDM\b"],
        notes=notes,
        label_col="has_diabetes",
    )
    stats = build_stats([r"\bdiabetes\b", r"\bDM\b"], scored, notes, "T2DM")
    by_pattern = {p.pattern: p for p in stats.per_pattern}
    # removing DM leaves only diabetes, which catches 1/2 positives.
    assert by_pattern[r"\bDM\b"].recall_if_removed == 0.5


def test_fuzz_no_note_text_leaks_on_real_mimic():
    notes = sample_notes(load_test(), n=1000, seed=42)
    scored = score_patterns(
        patterns=[r"\bdiabetes\b", r"\bDM\b", "AF"],
        notes=notes,
        label_col="has_diabetes",
    )
    stats = build_stats(
        patterns=[r"\bdiabetes\b", r"\bDM\b", "AF"],
        score=scored,
        notes=notes,
        medical_intent="T2DM",
    )
    dumped = stats.to_json()
    for text in notes["text"].fillna(""):
        if not text:
            continue
        for start in range(0, min(len(text), 200), 40):
            window = text[start : start + 40].strip()
            if len(window) >= 40:
                assert window not in dumped, f"PHI leak: {window!r} appeared in stats"
