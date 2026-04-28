"""Run the 8-session canonical sequence described in the design doc.

Each session runs against the same CodelistStore — stateful, so session N
sees what sessions 1..N-1 registered. Produces:
  data/registry.sqlite
  data/sessions/<persona-id>.json × 8
"""
from pathlib import Path

from code.personas.prompts import PERSONAS
from code.personas.session import run_session
from code.registry.search import RegistrySearch
from code.registry.store import CodelistStore

SEQUENCE = [
    ("priya", "Priya registers T2DM"),
    ("jordan", "Jordan asks for afib (miss, triggers autoresearch)"),
    ("marcus", "Marcus asks vaguely for diabetes (duplication catch)"),
    ("sam", "Sam asks for CKD stage 3+"),
    ("dr_chen", "Dr. Chen forks T2DM to exclude gestational"),
    ("marcus", "Marcus returns for pediatric diabetes (new fork)"),
    ("jordan", "Jordan returns for any afib (reuse)"),
    ("priya", "Priya revisits T2DM edge case"),
]


def main():
    db_path = Path("data/registry.sqlite")
    if db_path.exists():
        db_path.unlink()
    store = CodelistStore(db_path=db_path)
    search = RegistrySearch(store)

    for i, (persona_key, description) in enumerate(SEQUENCE, 1):
        print(f"\n=== Session {i}: {description} ===")
        record = run_session(PERSONAS[persona_key], store, search)
        print(f"  outcome: {record.outcome}, turns: {len(record.transcript)}")


if __name__ == "__main__":
    main()
