"""Tool definitions for the advisor agent. Consumers: code/agent/advisor.py."""
from typing import Any

from code.registry.search import RegistrySearch
from code.registry.store import Codelist, CodelistStore

TOOL_DEFS = [
    {
        "name": "search_registry",
        "description": (
            "Search existing codelists by a natural-language description of medical "
            "intent. Returns up to 3 semantic matches with similarity scores."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
    {
        "name": "get_codelist",
        "description": "Retrieve full details of a codelist by id.",
        "input_schema": {
            "type": "object",
            "properties": {"id": {"type": "string"}},
            "required": ["id"],
        },
    },
    {
        "name": "start_autoresearch",
        "description": (
            "Kick off an iterative Claude-engineer autoresearch loop to produce a new "
            "codelist from PHI-safe aggregate statistics. Blocks until complete. Returns "
            "run summary including test F1."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "concept_key": {"type": "string", "enum": ["diabetes", "afib", "ckd"]},
                "medical_intent": {"type": "string"},
            },
            "required": ["concept_key", "medical_intent"],
        },
    },
    {
        "name": "register_codelist",
        "description": (
            "Store a codelist in the registry. Only call after the user has confirmed "
            "they want to keep it."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "concept_label": {"type": "string"},
                "medical_intent": {"type": "string"},
                "patterns": {"type": "array", "items": {"type": "string"}},
                "parent_id": {"type": ["string", "null"]},
                "autoresearch_run_id": {"type": "string"},
                "test_f1": {"type": "number"},
                "test_precision": {"type": "number"},
                "test_recall": {"type": "number"},
            },
            "required": [
                "concept_label",
                "medical_intent",
                "patterns",
                "autoresearch_run_id",
                "test_f1",
                "test_precision",
                "test_recall",
            ],
        },
    },
]


class ToolRuntime:
    def __init__(
        self,
        store: CodelistStore,
        search: RegistrySearch,
        current_persona: str,
        current_session: str,
    ):
        self.store = store
        self.search = search
        self.persona = current_persona
        self.session = current_session

    def dispatch(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name == "search_registry":
            hits = self.search.search(args["query"], k=3)
            return {
                "hits": [
                    {
                        "id": h.codelist.id,
                        "concept_label": h.codelist.concept_label,
                        "medical_intent": h.codelist.medical_intent,
                        "score": h.score,
                        "test_f1": h.codelist.test_f1,
                        "created_by_persona": h.codelist.created_by_persona,
                    }
                    for h in hits
                ]
            }
        if name == "get_codelist":
            c = self.store.get(args["id"])
            return {
                "id": c.id,
                "concept_label": c.concept_label,
                "medical_intent": c.medical_intent,
                "patterns": c.patterns,
                "parent_id": c.parent_id,
                "created_by_persona": c.created_by_persona,
                "test_f1": c.test_f1,
                "test_precision": c.test_precision,
                "test_recall": c.test_recall,
            }
        if name == "start_autoresearch":
            from code.autoresearch.loop import run_autoresearch
            from code.common.concepts import CONCEPTS

            cfg = CONCEPTS[args["concept_key"]]
            summary = run_autoresearch(args["concept_key"], args["medical_intent"], cfg.label_col)
            return {
                "run_id": summary.run_id,
                "test_f1": summary.test_f1,
                "test_precision": summary.test_precision,
                "test_recall": summary.test_recall,
                "num_patterns": len(summary.final_patterns),
                "num_iterations": len(summary.iterations),
                "patterns": summary.final_patterns,
            }
        if name == "register_codelist":
            cid = self.store.insert(
                Codelist(
                    concept_label=args["concept_label"],
                    medical_intent=args["medical_intent"],
                    patterns=args["patterns"],
                    parent_id=args.get("parent_id"),
                    created_by_persona=self.persona,
                    created_in_session=self.session,
                    autoresearch_run_id=args["autoresearch_run_id"],
                    test_f1=args["test_f1"],
                    test_precision=args["test_precision"],
                    test_recall=args["test_recall"],
                )
            )
            return {"id": cid}
        raise ValueError(f"unknown tool: {name}")
