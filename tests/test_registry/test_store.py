import pytest

from code.registry.store import Codelist, CodelistStore


@pytest.fixture
def store(tmp_path):
    return CodelistStore(db_path=tmp_path / "reg.sqlite")


def test_insert_and_get_roundtrip(store):
    cid = store.insert(
        Codelist(
            concept_label="Type 2 Diabetes",
            medical_intent="T2DM in adult inpatients",
            patterns=[r"\bdiabetes\b", r"\bT2DM\b"],
            created_by_persona="Priya",
            created_in_session="session-1",
            autoresearch_run_id="diabetes-abc123",
            test_f1=0.78,
            test_precision=0.72,
            test_recall=0.85,
        )
    )
    got = store.get(cid)
    assert got.concept_label == "Type 2 Diabetes"
    assert got.patterns == [r"\bdiabetes\b", r"\bT2DM\b"]
    assert got.parent_id is None


def test_fork_preserves_parent_link(store):
    parent = store.insert(
        Codelist(
            concept_label="T2DM",
            medical_intent="T2DM adult",
            patterns=[r"\bdiabetes\b"],
            created_by_persona="Priya",
            created_in_session="s1",
            autoresearch_run_id="r1",
            test_f1=0.75,
            test_precision=0.7,
            test_recall=0.8,
        )
    )
    child = store.insert(
        Codelist(
            concept_label="T2DM (no gestational)",
            medical_intent="T2DM excluding gestational",
            patterns=[r"\bdiabetes\b", r"(?!gestational)"],
            parent_id=parent,
            created_by_persona="Dr. Chen",
            created_in_session="s5",
            autoresearch_run_id="r2",
            test_f1=0.74,
            test_precision=0.75,
            test_recall=0.73,
        )
    )
    assert store.get(child).parent_id == parent


def test_list_all_returns_in_creation_order(store):
    ids = [
        store.insert(
            Codelist(
                concept_label=f"C{i}",
                medical_intent=f"i{i}",
                patterns=["x"],
                created_by_persona="p",
                created_in_session="s",
                autoresearch_run_id=f"r{i}",
                test_f1=0.1,
                test_precision=0.1,
                test_recall=0.1,
            )
        )
        for i in range(3)
    ]
    assert [c.id for c in store.list_all()] == ids
