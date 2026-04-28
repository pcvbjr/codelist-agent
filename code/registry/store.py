import json
import sqlite3
import uuid
from dataclasses import dataclass, field
from pathlib import Path

SCHEMA_SQL = (Path(__file__).parent / "schema.sql").read_text()


@dataclass
class Codelist:
    concept_label: str
    medical_intent: str
    patterns: list[str]
    created_by_persona: str
    created_in_session: str
    autoresearch_run_id: str
    test_f1: float
    test_precision: float
    test_recall: float
    parent_id: str | None = None
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    created_at: str = ""


class CodelistStore:
    def __init__(self, db_path: Path):
        self._conn = sqlite3.connect(db_path)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(SCHEMA_SQL)

    def insert(self, c: Codelist) -> str:
        self._conn.execute(
            """INSERT INTO codelists (
                id, concept_label, medical_intent, patterns_json, parent_id,
                created_by_persona, created_in_session, autoresearch_run_id,
                test_f1, test_precision, test_recall
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                c.id,
                c.concept_label,
                c.medical_intent,
                json.dumps(c.patterns),
                c.parent_id,
                c.created_by_persona,
                c.created_in_session,
                c.autoresearch_run_id,
                c.test_f1,
                c.test_precision,
                c.test_recall,
            ),
        )
        self._conn.commit()
        return c.id

    def _row_to_codelist(self, row) -> Codelist:
        return Codelist(
            id=row["id"],
            concept_label=row["concept_label"],
            medical_intent=row["medical_intent"],
            patterns=json.loads(row["patterns_json"]),
            parent_id=row["parent_id"],
            created_by_persona=row["created_by_persona"],
            created_in_session=row["created_in_session"],
            autoresearch_run_id=row["autoresearch_run_id"],
            test_f1=row["test_f1"],
            test_precision=row["test_precision"],
            test_recall=row["test_recall"],
            created_at=row["created_at"],
        )

    def get(self, id: str) -> Codelist:
        row = self._conn.execute("SELECT * FROM codelists WHERE id = ?", (id,)).fetchone()
        if row is None:
            raise KeyError(id)
        return self._row_to_codelist(row)

    def list_all(self) -> list[Codelist]:
        rows = self._conn.execute(
            "SELECT * FROM codelists ORDER BY rowid"
        ).fetchall()
        return [self._row_to_codelist(r) for r in rows]
