"""PHI-safe pattern statistics. Only aggregate counts, no note text."""
import json
from dataclasses import asdict, dataclass, field

import pandas as pd
from sklearn.metrics import precision_score, recall_score

from code.autoresearch.med_lexicon import is_medication_only
from code.data.scorer import ScoreResult


@dataclass
class PatternStats:
    pattern: str
    pattern_id: str
    is_medication_only: bool

    tp_count: int
    fp_count: int
    hit_rate_overall: float
    hit_rate_pos: float
    hit_rate_neg: float

    unique_true_positives: int
    unique_false_positives: int

    precision_if_removed: float
    recall_if_removed: float


@dataclass
class EnsembleStats:
    medical_intent: str
    num_patterns: int
    num_notes: int
    num_positive: int
    num_negative: int
    label_prevalence: float

    precision: float
    recall: float
    f1: float
    true_positive: int
    false_positive: int
    false_negative: int
    true_negative: int

    per_pattern: list[PatternStats]
    skipped_patterns: list[str] = field(default_factory=list)

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2)


def build_stats(
    patterns: list[str],
    score: ScoreResult,
    notes: pd.DataFrame,
    medical_intent: str,
) -> EnsembleStats:
    label_col = next(c for c in notes.columns if c.startswith("has_"))
    y_true = notes[label_col].tolist()
    n_pos = sum(y_true)
    n_neg = len(y_true) - n_pos

    per_pattern: list[PatternStats] = []
    for idx, pat in enumerate(patterns):
        if pat in score.skipped_patterns:
            continue
        hits = score.per_pattern_hits.get(pat, [])
        hits_set = set(hits)
        tps = [i for i in hits if y_true[i] == 1]
        fps = [i for i in hits if y_true[i] == 0]

        # uniqueness: rows this pattern catches that no other pattern does
        other_hits: set[int] = set()
        for other in patterns:
            if other == pat or other in score.skipped_patterns:
                continue
            other_hits.update(score.per_pattern_hits.get(other, []))
        unique_tps = sum(1 for i in tps if i not in other_hits)
        unique_fps = sum(1 for i in fps if i not in other_hits)

        # leave-one-out
        loo_pred = [0] * len(y_true)
        for other in patterns:
            if other == pat or other in score.skipped_patterns:
                continue
            for j in score.per_pattern_hits.get(other, []):
                loo_pred[j] = 1
        loo_precision = float(precision_score(y_true, loo_pred, zero_division=0))
        loo_recall = float(recall_score(y_true, loo_pred, zero_division=0))

        per_pattern.append(
            PatternStats(
                pattern=pat,
                pattern_id=f"p{idx}",
                is_medication_only=is_medication_only(pat),
                tp_count=len(tps),
                fp_count=len(fps),
                hit_rate_overall=len(hits_set) / len(y_true) if y_true else 0.0,
                hit_rate_pos=len(tps) / n_pos if n_pos else 0.0,
                hit_rate_neg=len(fps) / n_neg if n_neg else 0.0,
                unique_true_positives=unique_tps,
                unique_false_positives=unique_fps,
                precision_if_removed=loo_precision,
                recall_if_removed=loo_recall,
            )
        )

    return EnsembleStats(
        medical_intent=medical_intent,
        num_patterns=len(patterns),
        num_notes=len(y_true),
        num_positive=n_pos,
        num_negative=n_neg,
        label_prevalence=n_pos / len(y_true) if y_true else 0.0,
        precision=score.precision,
        recall=score.recall,
        f1=score.f1,
        true_positive=score.true_positive,
        false_positive=score.false_positive,
        false_negative=score.false_negative,
        true_negative=score.true_negative,
        per_pattern=per_pattern,
        skipped_patterns=score.skipped_patterns,
    )
