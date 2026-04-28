"""Generate figures for the report from data/headline_results.json,
data/registry.sqlite, and data/autoresearch_runs/.

Outputs to data/figures/:
  f1_comparison.png      — grouped bars, prior vs autoresearch, per concept
  iteration_trajectory.png — per-concept F1 over iters across all runs
  registry_provenance.png — parent-child DAG from the registry
"""
import csv
import json
import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt

DATA = Path("data")
FIGS = DATA / "figures"
FIGS.mkdir(parents=True, exist_ok=True)


def fig_f1_comparison(path: Path) -> None:
    results_path = DATA / "headline_results.json"
    if not results_path.exists():
        print(f"skip f1_comparison: {results_path} not found")
        return
    results = json.loads(results_path.read_text())
    concepts = list(results.keys())
    prior = [results[c]["prior_best_f1"] for c in concepts]
    auto = [results[c]["autoresearch_test_f1"] for c in concepts]

    x = range(len(concepts))
    w = 0.35
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar([i - w / 2 for i in x], prior, w, label="Prior /LLMs/ best (few-shot)")
    ax.bar([i + w / 2 for i in x], auto, w, label="Autoresearch loop")
    ax.set_xticks(list(x))
    ax.set_xticklabels([c.upper() for c in concepts])
    ax.set_ylabel("Test F1")
    ax.set_ylim(0, 1)
    ax.set_title("F1: autoresearch vs prior single-shot baseline")
    ax.legend()
    for i, (p, a) in enumerate(zip(prior, auto)):
        ax.text(i - w / 2, p + 0.01, f"{p:.2f}", ha="center", fontsize=9)
        ax.text(i + w / 2, a + 0.01, f"{a:.2f}", ha="center", fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"wrote {path}")


def fig_iteration_trajectory(path: Path) -> None:
    runs_dir = DATA / "autoresearch_runs"
    if not runs_dir.exists():
        print(f"skip iteration_trajectory: {runs_dir} not found")
        return

    by_concept: dict[str, list[list[float]]] = {}
    for run in sorted(runs_dir.iterdir()):
        tsv = run / "iterations.tsv"
        summary = run / "summary.json"
        if not tsv.exists() or not summary.exists():
            continue
        s = json.loads(summary.read_text())
        concept = s["concept_key"]
        with tsv.open() as f:
            reader = csv.DictReader(f, delimiter="\t")
            f1s = [float(row["train_f1"]) for row in reader]
        by_concept.setdefault(concept, []).append(f1s)

    if not by_concept:
        print("skip iteration_trajectory: no runs found")
        return

    fig, axes = plt.subplots(1, len(by_concept), figsize=(4 * len(by_concept), 3.5), sharey=True)
    if len(by_concept) == 1:
        axes = [axes]
    for ax, (concept, traces) in zip(axes, sorted(by_concept.items())):
        for t in traces:
            ax.plot(range(len(t)), t, marker="o", alpha=0.6)
        ax.set_title(concept.upper())
        ax.set_xlabel("iter")
        ax.set_ylim(0, 1)
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("Train F1")
    fig.suptitle("Per-iteration train F1 across autoresearch runs")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"wrote {path}")


def fig_registry_provenance(path: Path) -> None:
    db = DATA / "registry.sqlite"
    if not db.exists():
        print(f"skip registry_provenance: {db} not found")
        return
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT id, concept_label, parent_id, test_f1, created_by_persona FROM codelists ORDER BY rowid"
    ).fetchall()
    if not rows:
        print("skip registry_provenance: empty registry")
        return

    children: dict[str | None, list[str]] = {}
    for r in rows:
        children.setdefault(r["parent_id"], []).append(r["id"])

    # Layered layout: roots at left, forks stepping right.
    depth: dict[str, int] = {}
    def assign_depth(node_id: str, d: int):
        depth[node_id] = d
        for c in children.get(node_id, []):
            assign_depth(c, d + 1)

    for root in children.get(None, []):
        assign_depth(root, 0)

    # Assign y by creation order within each depth.
    at_depth: dict[int, list[str]] = {}
    for r in rows:
        d = depth.get(r["id"], 0)
        at_depth.setdefault(d, []).append(r["id"])
    pos: dict[str, tuple[float, float]] = {}
    for d, ids in at_depth.items():
        for i, nid in enumerate(ids):
            pos[nid] = (d * 2.0, -i * 1.2)

    fig, ax = plt.subplots(figsize=(max(6, 2 * (max(depth.values()) + 1)), max(3, 1.3 * len(rows))))
    # edges
    for r in rows:
        if r["parent_id"] and r["parent_id"] in pos:
            x0, y0 = pos[r["parent_id"]]
            x1, y1 = pos[r["id"]]
            ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                        arrowprops=dict(arrowstyle="->", color="#888"))
    # nodes
    def _short(s: str, n: int = 40) -> str:
        return s if len(s) <= n else s[: n - 1] + "…"

    for r in rows:
        x, y = pos[r["id"]]
        label = f"{_short(r['concept_label'])}\nby {r['created_by_persona']}\nF1={r['test_f1']:.2f}"
        ax.text(x, y, label, ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.4", fc="#eef", ec="#446"))
    ax.set_xlim(-1, max(depth.values()) * 2.0 + 1)
    ax.set_ylim(min(y for _, y in pos.values()) - 1, 1)
    ax.axis("off")
    ax.set_title("Registry provenance (arrows: parent → fork)")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"wrote {path}")


def main():
    fig_f1_comparison(FIGS / "f1_comparison.png")
    fig_iteration_trajectory(FIGS / "iteration_trajectory.png")
    fig_registry_provenance(FIGS / "registry_provenance.png")


if __name__ == "__main__":
    main()
