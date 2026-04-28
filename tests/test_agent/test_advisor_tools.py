import pytest

from code.agent.tools import ToolRuntime
from code.registry.search import RegistrySearch
from code.registry.store import Codelist, CodelistStore


@pytest.fixture
def runtime(tmp_path):
    store = CodelistStore(db_path=tmp_path / "r.sqlite")
    store.insert(
        Codelist(
            concept_label="T2DM",
            medical_intent="T2DM in adults",
            patterns=[r"\bdiabetes\b"],
            created_by_persona="Priya",
            created_in_session="s1",
            autoresearch_run_id="r1",
            test_f1=0.78,
            test_precision=0.7,
            test_recall=0.88,
        )
    )
    return ToolRuntime(
        store=store,
        search=RegistrySearch(store),
        current_persona="Test",
        current_session="ts",
    )


def test_search_registry_returns_hits(runtime):
    out = runtime.dispatch("search_registry", {"query": "diabetes adults"})
    assert out["hits"]
    assert out["hits"][0]["concept_label"] == "T2DM"


def test_get_codelist_returns_full_record(runtime):
    search_out = runtime.dispatch("search_registry", {"query": "diabetes"})
    cid = search_out["hits"][0]["id"]
    got = runtime.dispatch("get_codelist", {"id": cid})
    assert got["concept_label"] == "T2DM"
    assert got["patterns"] == [r"\bdiabetes\b"]


def test_register_codelist_roundtrips_through_store(runtime):
    out = runtime.dispatch(
        "register_codelist",
        {
            "concept_label": "CKD3+",
            "medical_intent": "CKD stage 3 or higher",
            "patterns": [r"\bCKD\b"],
            "parent_id": None,
            "autoresearch_run_id": "r99",
            "test_f1": 0.6,
            "test_precision": 0.5,
            "test_recall": 0.75,
        },
    )
    assert runtime.store.get(out["id"]).concept_label == "CKD3+"


def test_unknown_tool_raises(runtime):
    with pytest.raises(ValueError):
        runtime.dispatch("not_a_tool", {})
