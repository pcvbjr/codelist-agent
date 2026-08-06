# Codelist Agent

An agentic, PHI-aware workflow for building and reusing regex phenotype codelists from MIMIC-IV discharge summaries.

Clinical-research teams repeatedly translate cohort definitions such as “adult inpatients with Type 2 diabetes, excluding gestational diabetes” into executable rules. Codelist Agent helps a researcher clarify that intent, find an existing definition to reuse or fork, and—when needed—run an iterative pattern-engineering loop against labeled notes.

The system combines:

- a tool-using advisor that clarifies cohort intent and searches a shared codelist registry;
- an autoresearch engineer that proposes and revises regex patterns from aggregate performance statistics;
- a local scorer that evaluates patterns without sending note text to an LLM;
- a lineage-aware SQLite registry with semantic search and parent-child provenance; and
- a read-only FastAPI viewer for sessions, registered codelists, and autoresearch runs.

> **Research prototype:** This project is not a medical device and is not intended for clinical decision-making.

## Results

The recorded project runs improved F1 over the preceding single-shot, few-shot baseline for all three evaluated concepts.

| Concept | Prior best F1 | Autoresearch F1 | Change | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| Diabetes mellitus | 0.750 | 0.788 | +0.038 | 0.728 | 0.857 |
| Atrial fibrillation | 0.840 | 0.847 | +0.007 | 0.862 | 0.834 |
| Chronic kidney disease | 0.570 | 0.722 | +0.152 | 0.661 | 0.795 |

![F1 comparison between the prior baseline and the autoresearch loop](data/figures/f1_comparison.png)

The exact recorded values, run IDs, iteration counts, and final pattern counts are in [`data/headline_results.json`](data/headline_results.json). The prior values are the best single-shot, few-shot `llama3.1:8b` results from an earlier project. In the current implementation, the autoresearch loop draws two deterministic 5,000-row samples from `test_set.parquet`. Because the first sample's index is reset before the second is constructed, the code does not currently guarantee that those samples are disjoint. Treat these results as exploratory project evidence, not a held-out clinical benchmark.

## How it works

```text
Researcher or simulated user
            |
            v
   Tool-using advisor
      |            |
      |            +------> SQLite registry + semantic search
      |                        reuse / fork / provenance
      v
Autoresearch requested
      |
      v
Claude pattern engineer  <---- aggregate precision, recall, F1,
      |                         hit rates, unique hits, and
      | regex proposals         leave-one-out effects
      v
Local regex scorer  <---------- labeled MIMIC-IV notes
      |
      +------> repeat until improvement stops
      |
      v
Advisor presents results and registers only after user confirmation
```

The advisor is instructed to search the registry before creating a new codelist, recommend reuse when an existing definition fits, ask targeted questions when the request is underspecified, and preserve lineage when a researcher forks an existing definition.

The autoresearch loop starts with an LLM-generated pattern set, scores it locally, and returns only aggregate diagnostics to the engineer. Candidate revisions are retained only when they improve optimization-sample F1; the loop stops after the iteration limit or two consecutive non-improving proposals. The selected pattern set is then scored on the second deterministic sample described above.

## PHI boundary

Raw note text stays inside the local data and scoring path:

- [`code/data/mimic.py`](code/data/mimic.py) loads the credentialed parquet files.
- [`code/data/scorer.py`](code/data/scorer.py) applies regex patterns to note text and computes metrics locally.
- LLM-facing modules receive medical intent, patterns, and aggregate statistics—not notes or matched spans.
- [`tests/test_phi_boundary.py`](tests/test_phi_boundary.py) fails if a Python file imports both the Anthropic SDK and the MIMIC loader.
- `.gitignore` excludes the MIMIC parquets and generated runtime state.

The boundary is structural, but this remains a research prototype rather than a formally audited privacy system.

## Repository map

| Path | Responsibility |
| --- | --- |
| [`code/agent/`](code/agent) | Advisor system prompt, Anthropic tool loop, and registry/autoresearch tool adapters |
| [`code/autoresearch/`](code/autoresearch) | Pattern-engineering thread, aggregate diagnostics, iteration policy, and local orchestration |
| [`code/common/`](code/common) | Evaluated concept and label-column definitions |
| [`code/data/`](code/data) | **Source code** for loading local MIMIC parquets and scoring regex patterns |
| [`code/personas/`](code/personas) | Simulated clinical-research users and multi-turn session orchestration |
| [`code/registry/`](code/registry) | SQLite persistence, codelist lineage, and MiniLM semantic search |
| [`code/viewer/`](code/viewer) | Read-only FastAPI/Jinja viewer for sessions, registry entries, and run details |
| [`scripts/`](scripts) | Entry points for headline runs, the canonical eight-session sequence, and figures |
| [`tests/`](tests) | Tests for scoring, search, persistence, agent tools, autoresearch, viewer behavior, and the PHI boundary |
| [`data/`](data) | Committed result JSON and report figures; local credentialed inputs and generated run state also live here but are gitignored |
| [`notebooks/results.ipynb`](notebooks/results.ipynb) | Results exploration for headline runs, iteration trajectories, registry state, and session outcomes |
| [`materials/`](materials) | ACM-style project report and presentation slides |

### What belongs in `data/`

The top-level `data/` directory has three distinct roles:

1. **Credentialed inputs, not committed:** `train_set.parquet` and `test_set.parquet`.
2. **Generated runtime state, not committed:** `autoresearch_runs/`, `sessions/`, and `registry.sqlite`.
3. **Shareable results, committed:** `headline_results.json` and the PNGs under `figures/`.

By contrast, `code/data/` contains Python modules—not data files.

## Setup

### Prerequisites

- Python 3.11+
- an Anthropic API key
- credentialed access to MIMIC-IV-Note through PhysioNet
- local `train_set.parquet` and `test_set.parquet` files with these columns:
  - `hadm_id`
  - `text`
  - `has_diabetes`
  - `has_afib`
  - `has_ckd`

Create the environment:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create `.env` in the repository root:

```dotenv
ANTHROPIC_API_KEY=your-key-here
```

Place the credentialed inputs at:

```text
data/train_set.parquet
data/test_set.parquet
```

The current autoresearch implementation reads `test_set.parquet`; `train_set.parquet` is used by data-integrity tests and preserves the earlier few-shot split.

## Run and inspect

Run the local tests that do not invoke Claude or a long-running autoresearch loop:

```bash
pytest -m "not claude and not slow"
```

Generate or reuse the three headline concept results:

```bash
python -m scripts.run_all_concepts
```

This writes `data/headline_results.json` and per-run state under `data/autoresearch_runs/`. Existing concepts in the headline JSON are treated as cached and skipped.

Run the canonical eight-session simulation against one shared registry:

```bash
python -m scripts.run_canonical_sequence
```

This recreates `data/registry.sqlite` and writes session records under `data/sessions/`.

Generate the report figures:

```bash
python -m scripts.make_figures
```

Start the read-only viewer:

```bash
uvicorn code.viewer.app:app --reload --port 8080
```

Then open [http://localhost:8080](http://localhost:8080). The viewer exposes session history at `/`, the codelist registry at `/registry`, and individual autoresearch runs at `/autoresearch/{run_id}`.

Calls that reach Claude consume API tokens. The full workflow also requires the local credentialed dataset.

## Evaluation harness

[`scripts/run_canonical_sequence.py`](scripts/run_canonical_sequence.py) runs eight stateful sessions against a single registry. Five scripted researcher personas exercise distinct behaviors, including:

- creating a carefully specified Type 2 diabetes definition;
- triggering autoresearch after a registry miss;
- catching a vague request that should reuse an existing codelist;
- creating a narrower CKD definition; and
- forking an existing definition while preserving provenance.

The personas themselves are LLM-simulated users. This harness evaluates the advisor workflow; it is not user research with real clinicians.

## Project context

This repository was developed individually as a high-risk final project for an AI in Healthcare course. The implementation, recorded results, [`report`](materials/report.pdf), and [`presentation slides`](materials/codelist_agent.pptx) are included here. See [`LLM_USE.md`](LLM_USE.md) for the development disclosure.
