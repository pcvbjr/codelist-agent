import json
from pathlib import Path

from code.autoresearch.loop import run_autoresearch
from code.common.concepts import CONCEPTS

INTENTS = {
    "diabetes": "Diabetes mellitus (Type 1 or Type 2) in adult inpatients.",
    "afib": "Atrial fibrillation (paroxysmal or persistent) in adult inpatients.",
    "ckd": "Chronic kidney disease (any stage) in adult inpatients.",
}

# Prior LLMs project best single-shot few-shot F1 on held-out test (llama3.1:8b):
PRIOR_BEST = {
    "diabetes": 0.75,
    "afib": 0.84,
    "ckd": 0.57,
}


def main():
    out_path = Path("data/headline_results.json")
    results: dict = json.loads(out_path.read_text()) if out_path.exists() else {}
    for key, concept in CONCEPTS.items():
        if key in results:
            print(f"=== {key} (cached) ===")
            continue
        print(f"=== {key} ===")
        summary = run_autoresearch(key, INTENTS[key], concept.label_col)
        results[key] = {
            "run_id": summary.run_id,
            "autoresearch_test_f1": summary.test_f1,
            "autoresearch_test_precision": summary.test_precision,
            "autoresearch_test_recall": summary.test_recall,
            "prior_best_f1": PRIOR_BEST[key],
            "delta": summary.test_f1 - PRIOR_BEST[key],
            "num_iterations": len(summary.iterations),
            "final_pattern_count": len(summary.final_patterns),
        }
        print(json.dumps(results[key], indent=2))
        out_path.write_text(json.dumps(results, indent=2))  # checkpoint after each concept
    print("\n=== ALL CONCEPTS ===")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
