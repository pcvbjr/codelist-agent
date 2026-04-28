import pytest

from code.autoresearch.engineer import (
    EngineerThread,
    _normalize_escapes,
    _parse_patterns,
    propose_initial,
    revise,
)
from code.autoresearch.pattern_stats import EnsembleStats, PatternStats


def test_normalize_escapes_collapses_doubled_backslash_before_metachars():
    assert _normalize_escapes(r"\\bdiabetes\\b") == r"\bdiabetes\b"
    assert _normalize_escapes(r"\\s+mg") == r"\s+mg"
    assert _normalize_escapes(r"\\w{3}") == r"\w{3}"


def test_normalize_escapes_leaves_intentional_literal_backslashes_alone():
    # `\.` is a valid escape for literal dot; the normalization only touches metachars
    assert _normalize_escapes(r"E11\.[0-9]") == r"E11\.[0-9]"


def test_parse_patterns_normalizes_before_compile():
    raw = '{"patterns": ["\\\\\\\\bdiabetes\\\\\\\\b", "\\\\\\\\s+mg"]}'
    # ↑ JSON-encoded "\\bdiabetes\\b" and "\\s+mg" (the literal-backslash forms)
    out = _parse_patterns(raw)
    assert out == [r"\bdiabetes\b", r"\s+mg"]


@pytest.mark.claude
def test_engineer_proposes_patterns_for_diabetes():
    thread = EngineerThread(medical_intent="Type 2 diabetes mellitus in adult inpatients")
    patterns = propose_initial(thread)
    assert len(patterns) >= 3
    assert any("diabet" in p.lower() for p in patterns)


@pytest.mark.claude
def test_engineer_revises_away_bare_abbreviation():
    thread = EngineerThread(medical_intent="Type 2 diabetes mellitus")
    # seed the thread with an initial proposal then feed back stats that flag DM
    patterns = propose_initial(thread)
    stats = EnsembleStats(
        medical_intent="Type 2 diabetes mellitus",
        num_patterns=len(patterns),
        num_notes=5000,
        num_positive=500,
        num_negative=4500,
        label_prevalence=0.1,
        precision=0.3,
        recall=0.95,
        f1=0.45,
        true_positive=475,
        false_positive=1108,
        false_negative=25,
        true_negative=3392,
        per_pattern=[
            PatternStats(
                pattern="DM",
                pattern_id="p0",
                is_medication_only=False,
                tp_count=300,
                fp_count=800,
                hit_rate_overall=0.22,
                hit_rate_pos=0.6,
                hit_rate_neg=0.18,
                unique_true_positives=50,
                unique_false_positives=700,
                precision_if_removed=0.85,
                recall_if_removed=0.85,
            ),
        ],
    )
    revised = revise(thread, stats)
    # engineer should either drop DM or wrap in boundaries
    assert not any(p == "DM" for p in revised)
