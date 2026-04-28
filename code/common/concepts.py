from dataclasses import dataclass


@dataclass(frozen=True)
class Concept:
    key: str
    name: str
    label_col: str


CONCEPTS: dict[str, Concept] = {
    "diabetes": Concept("diabetes", "diabetes mellitus", "has_diabetes"),
    "afib": Concept("afib", "atrial fibrillation", "has_afib"),
    "ckd": Concept("ckd", "chronic kidney disease", "has_ckd"),
}
