import pandas as pd

from code.data.mimic import load_test, load_train, sample_notes


def test_load_train_returns_dataframe_with_expected_columns():
    df = load_train()
    assert isinstance(df, pd.DataFrame)
    assert {"hadm_id", "text", "has_diabetes", "has_afib", "has_ckd"} <= set(df.columns)
    assert len(df) < 50  # small few-shot train split from prior LLMs project


def test_load_test_is_large_and_disjoint_from_train():
    train = load_train()
    test = load_test()
    assert len(test) > 50_000
    assert set(train["hadm_id"]).isdisjoint(set(test["hadm_id"]))


def test_sample_notes_returns_requested_size_deterministically():
    a = sample_notes(load_test(), n=500, seed=1)
    b = sample_notes(load_test(), n=500, seed=1)
    assert len(a) == 500
    assert a["hadm_id"].tolist() == b["hadm_id"].tolist()
