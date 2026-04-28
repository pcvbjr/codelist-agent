import pytest

from code.registry.search import RegistrySearch
from code.registry.store import Codelist, CodelistStore


@pytest.fixture
def search(tmp_path):
    store = CodelistStore(db_path=tmp_path / "s.sqlite")
    for label, intent in [
        ("Type 2 Diabetes", "T2DM in adult inpatients"),
        ("Atrial Fibrillation", "AFib (paroxysmal or persistent)"),
        ("Chronic Kidney Disease", "CKD any stage"),
    ]:
        store.insert(
            Codelist(
                concept_label=label,
                medical_intent=intent,
                patterns=["x"],
                created_by_persona="test",
                created_in_session="t",
                autoresearch_run_id="r",
                test_f1=0.7,
                test_precision=0.7,
                test_recall=0.7,
            )
        )
    return RegistrySearch(store)


def test_search_ranks_diabetes_above_afib_for_diabetes_query(search):
    hits = search.search("patients with sugar disease / hyperglycemia", k=3)
    assert hits[0].codelist.concept_label == "Type 2 Diabetes"


def test_search_returns_empty_on_empty_store(tmp_path):
    store = CodelistStore(db_path=tmp_path / "empty.sqlite")
    assert RegistrySearch(store).search("anything", k=3) == []
