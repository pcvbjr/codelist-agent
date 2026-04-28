"""PHI-side orchestrator. Reads MIMIC via the scorer, drives a Claude engineer
thread through the engineer module. This file never imports anthropic directly
and never passes note text to Claude-side modules."""
import csv
import json
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from code.autoresearch.engineer import EngineerThread, propose_initial, revise
from code.autoresearch.pattern_stats import build_stats
from code.data.mimic import load_test, sample_notes
from code.data.scorer import score_patterns

MAX_ITERATIONS = 5
EARLY_STOP_NO_IMPROVE = 2
TRAIN_SAMPLE_SIZE = 5000
EVAL_SAMPLE_SIZE = 5000


@dataclass
class IterationRecord:
    iter: int
    patterns: list[str]
    train_f1: float
    train_precision: float
    train_recall: float
    num_patterns: int
    status: str  # keep | discard | initial


@dataclass
class RunSummary:
    run_id: str
    concept_key: str
    medical_intent: str
    final_patterns: list[str]
    test_f1: float
    test_precision: float
    test_recall: float
    iterations: list[IterationRecord] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "run_id": self.run_id,
            "concept_key": self.concept_key,
            "medical_intent": self.medical_intent,
            "final_patterns": self.final_patterns,
            "test_f1": self.test_f1,
            "test_precision": self.test_precision,
            "test_recall": self.test_recall,
            "iterations": [vars(i) for i in self.iterations],
        }


def _run_dir(run_id: str) -> Path:
    d = Path("data/autoresearch_runs") / run_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def _write_tsv(records: list[IterationRecord], run_id: str) -> None:
    path = _run_dir(run_id) / "iterations.tsv"
    with path.open("w", newline="") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerow(
            ["iter", "train_f1", "train_precision", "train_recall", "num_patterns", "status"]
        )
        for rec in records:
            writer.writerow(
                [
                    rec.iter,
                    f"{rec.train_f1:.4f}",
                    f"{rec.train_precision:.4f}",
                    f"{rec.train_recall:.4f}",
                    rec.num_patterns,
                    rec.status,
                ]
            )


def run_autoresearch(concept_key: str, medical_intent: str, label_col: str) -> RunSummary:
    run_id = f"{concept_key}-{uuid.uuid4().hex[:8]}"

    full_test = load_test()
    train_sample = sample_notes(full_test, n=TRAIN_SAMPLE_SIZE, seed=1)
    remainder = full_test.drop(train_sample.index, errors="ignore")
    eval_sample = sample_notes(remainder, n=EVAL_SAMPLE_SIZE, seed=2)

    thread = EngineerThread(medical_intent=medical_intent)
    patterns = propose_initial(thread)
    score = score_patterns(patterns, train_sample, label_col)

    records: list[IterationRecord] = [
        IterationRecord(
            iter=0,
            patterns=patterns,
            train_f1=score.f1,
            train_precision=score.precision,
            train_recall=score.recall,
            num_patterns=len(patterns),
            status="initial",
        )
    ]

    best_patterns = patterns
    best_f1 = score.f1
    no_improve_streak = 0

    for it in range(1, MAX_ITERATIONS + 1):
        stats = build_stats(best_patterns, score, train_sample, medical_intent)
        new_patterns = revise(thread, stats)
        if not new_patterns:
            break
        new_score = score_patterns(new_patterns, train_sample, label_col)
        improved = new_score.f1 > best_f1 + 1e-6
        status = "keep" if improved else "discard"
        records.append(
            IterationRecord(
                iter=it,
                patterns=new_patterns,
                train_f1=new_score.f1,
                train_precision=new_score.precision,
                train_recall=new_score.recall,
                num_patterns=len(new_patterns),
                status=status,
            )
        )
        if improved:
            best_patterns = new_patterns
            best_f1 = new_score.f1
            score = new_score
            no_improve_streak = 0
        else:
            no_improve_streak += 1
            if no_improve_streak >= EARLY_STOP_NO_IMPROVE:
                break

    test_score = score_patterns(best_patterns, eval_sample, label_col)
    summary = RunSummary(
        run_id=run_id,
        concept_key=concept_key,
        medical_intent=medical_intent,
        final_patterns=best_patterns,
        test_f1=test_score.f1,
        test_precision=test_score.precision,
        test_recall=test_score.recall,
        iterations=records,
    )

    _write_tsv(records, run_id)
    (_run_dir(run_id) / "summary.json").write_text(json.dumps(summary.to_dict(), indent=2))
    return summary
