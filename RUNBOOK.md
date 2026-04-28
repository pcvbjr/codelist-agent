# Runbook

Order to run things in after `pip install -r requirements.txt` and with `ANTHROPIC_API_KEY` set in `.env` (or exported in your shell).

## Prereqs

- `.env` file in the project root with `ANTHROPIC_API_KEY=...`
- Parquets from `../LLMs/data/` copied into `data/` (`test_set.parquet`, `train_set.parquet`, `discharge_summaries.parquet`)

## Test tiers

```bash
# Fast tests (no network, no Claude):
.venv/bin/pytest -m "not claude and not slow"

# Full test suite (costs tokens and takes minutes):
.venv/bin/pytest
```

## Milestone 3 headline gate (~20–30 min, ~15–20 Opus calls)

```bash
.venv/bin/python -m scripts.run_all_concepts
# Writes data/headline_results.json
```

Inspect the resulting `autoresearch_test_f1` vs `prior_best_f1` per concept. If all three deltas are negative, STOP before running the canonical sequence and revisit the critic checklist.

Prior baselines (single-shot few-shot, llama3.1:8b):
- diabetes: 0.75
- afib: 0.84
- ckd: 0.57

## Milestone 7 canonical sequence (~1 hour, ~40 Claude persona turns + autoresearch loops)

```bash
.venv/bin/python -m scripts.run_canonical_sequence
# Writes data/registry.sqlite and data/sessions/*.json
```

## Milestone 8 viewer

```bash
.venv/bin/uvicorn code.viewer.app:app --reload --port 8080
# open http://localhost:8080
```

## Milestone 9 results notebook

Not yet written. Draft after M3 and M7 complete; uses `data/headline_results.json` and `data/registry.sqlite` as inputs.
