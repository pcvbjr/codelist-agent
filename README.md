# Codelist Agent

An agentic system that helps a clinical-research user build phenotype codelists from MIMIC-IV discharge summaries. Two LLM "personas" (an advisor and a critic-driven engineer) collaborate over a shared registry of regex patterns; an autoresearch loop iterates patterns against a held-out training split before the consultant proposes them to the user.

This repository is the code deliverable for the **AI in Healthcare** final project. The full write-up (ACM-style report) and recorded presentation are submitted separately.

## Layout

```
code/                  Python package
  agent/               Advisor persona (tool-using Claude)
  autoresearch/        Engineer/critic loop, regex pattern stats
  common/              Concept definitions
  data/                MIMIC loaders, scoring
  personas/            Session orchestration, prompts
  registry/            SQLite-backed pattern registry + search
  viewer/              FastAPI + Jinja viewer for sessions/registry
scripts/               Entry points (run_all_concepts, run_canonical_sequence, make_figures)
tests/                 pytest suite (incl. PHI-boundary test)
notebooks/results.ipynb  Results analysis used in the report
data/figures/          Figures rendered into the report
data/headline_results.json  Headline F1 numbers across concepts
```

## Quickstart

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
echo "ANTHROPIC_API_KEY=sk-ant-..." > .env
```

See `RUNBOOK.md` for the full sequence (fast tests → headline gate → canonical sequence → viewer → notebook).

## Data note (PHI)

This repo does **not** include MIMIC-IV data. Reproducing the runs requires PhysioNet credentialed access to MIMIC-IV-Note; place the parquets under `data/` as documented in `RUNBOOK.md`. Per-run agent transcripts and the SQLite registry are also excluded because they quote note text.

## Architecture note

The PHI boundary is load-bearing: no LLM is given raw note text. The advisor and engineer reason over regex patterns and aggregate match statistics; only the local pattern-evaluation code touches the parquets. See `tests/test_phi_boundary.py`.
