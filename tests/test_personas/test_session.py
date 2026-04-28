import pytest

from code.personas.prompts import PERSONAS


def test_all_personas_have_unique_keys_and_openings():
    keys = [p.key for p in PERSONAS.values()]
    assert len(keys) == len(set(keys))
    assert all(p.opening_message for p in PERSONAS.values())
    assert all(p.system_prompt for p in PERSONAS.values())


@pytest.mark.claude
@pytest.mark.slow
def test_priya_session_completes(tmp_path):
    from code.personas.session import run_session
    from code.registry.search import RegistrySearch
    from code.registry.store import CodelistStore

    store = CodelistStore(db_path=tmp_path / "r.sqlite")
    record = run_session(PERSONAS["priya"], store, RegistrySearch(store))
    assert record.outcome in {"satisfied", "abandoned", "turn_limit"}
    assert record.transcript
