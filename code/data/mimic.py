"""PHI BOUNDARY. Only PHI-side code (the scorer and the autoresearch orchestrator)
may import this module.

Any file that imports `anthropic` must NOT import this file. Enforced by the lint
check in tests/test_phi_boundary.py.
"""
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def load_train() -> pd.DataFrame:
    return pd.read_parquet(DATA_DIR / "train_set.parquet")


def load_test() -> pd.DataFrame:
    return pd.read_parquet(DATA_DIR / "test_set.parquet")


def sample_notes(df: pd.DataFrame, n: int, seed: int = 0) -> pd.DataFrame:
    if n >= len(df):
        return df.copy()
    return df.sample(n=n, random_state=seed).reset_index(drop=True)
