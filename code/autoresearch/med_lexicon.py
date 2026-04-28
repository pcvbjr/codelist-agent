DIABETES_MEDS = {"metformin", "insulin", "glipizide", "glyburide", "sitagliptin", "liraglutide"}
AFIB_MEDS = {
    "warfarin",
    "apixaban",
    "rivaroxaban",
    "dabigatran",
    "metoprolol",
    "diltiazem",
    "amiodarone",
}
CKD_MEDS = {"epoetin", "darbepoetin", "sevelamer", "calcitriol"}

ALL_MEDS = DIABETES_MEDS | AFIB_MEDS | CKD_MEDS


def is_medication_only(pattern: str) -> bool:
    """True if the pattern is nothing but a drug name (ignoring regex boundary markers)."""
    stripped = pattern.replace(r"\b", "").replace("(", "").replace(")", "").strip().lower()
    return stripped in ALL_MEDS
