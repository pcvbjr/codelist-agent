import re
import time
from dataclasses import dataclass, field

import pandas as pd
from sklearn.metrics import f1_score, precision_score, recall_score


@dataclass
class ScoreResult:
    predictions: list[int]
    precision: float
    recall: float
    f1: float
    true_positive: int
    false_positive: int
    false_negative: int
    true_negative: int
    per_pattern_hits: dict[str, list[int]]
    skipped_patterns: list[str] = field(default_factory=list)


def score_patterns(
    patterns: list[str],
    notes: pd.DataFrame,
    label_col: str,
    per_pattern_timeout_sec: float = 5.0,
) -> ScoreResult:
    """Apply each pattern, union the matches, and score against `label_col`.

    Skips patterns that fail to compile or exceed `per_pattern_timeout_sec` on
    the first 100 notes (same strategy as the prior LLMs project's evaluate.py).
    """
    texts = notes["text"].fillna("").tolist()
    y_true = notes[label_col].tolist()

    kept: list[tuple[str, re.Pattern]] = []
    skipped: list[str] = []
    for pat in patterns:
        try:
            compiled = re.compile(pat, re.IGNORECASE)
        except re.error:
            skipped.append(pat)
            continue
        start = time.time()
        for text in texts[:100]:
            compiled.search(text)
        if time.time() - start > per_pattern_timeout_sec:
            skipped.append(pat)
            continue
        kept.append((pat, compiled))

    per_pattern_hits: dict[str, list[int]] = {pat: [] for pat, _ in kept}
    predictions = [0] * len(texts)
    for i, text in enumerate(texts):
        matched = False
        for pat, compiled in kept:
            if compiled.search(text):
                per_pattern_hits[pat].append(i)
                matched = True
        predictions[i] = 1 if matched else 0

    tp = sum(1 for p, y in zip(predictions, y_true) if p == 1 and y == 1)
    fp = sum(1 for p, y in zip(predictions, y_true) if p == 1 and y == 0)
    fn = sum(1 for p, y in zip(predictions, y_true) if p == 0 and y == 1)
    tn = sum(1 for p, y in zip(predictions, y_true) if p == 0 and y == 0)

    return ScoreResult(
        predictions=predictions,
        precision=float(precision_score(y_true, predictions, zero_division=0)),
        recall=float(recall_score(y_true, predictions, zero_division=0)),
        f1=float(f1_score(y_true, predictions, zero_division=0)),
        true_positive=tp,
        false_positive=fp,
        false_negative=fn,
        true_negative=tn,
        per_pattern_hits=per_pattern_hits,
        skipped_patterns=skipped,
    )
