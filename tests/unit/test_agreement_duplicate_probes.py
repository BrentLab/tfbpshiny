"""
Perturbation agreement collapses duplicate probe rows to one per target.

A gene measured by two probes appears twice in a sample. Without collapsing, it could
occupy two places in a regulator's top-N list (leaving fewer than N distinct genes) and
count twice in the intersection.

"""

from __future__ import annotations

import duckdb
import pandas as pd

from tfbpshiny.materialize.comparison.agreement import agreement_pair_select_sql


def _conn() -> duckdb.DuckDBPyConnection:
    """
    Regulator R in sample 1.

    Dataset ``pert_a`` measures T0 with two probes (effects
    5 and 4.5) and T1-T4 once. ``pert_b`` has T0 (strongest), T7 and T8 once, then T1-T4
    weaker. With duplicates kept, a's top 3 is T0, T0, T1 and meets b's top 3 (T0, T7,
    T8) twice. Collapsed, a's top 3 is T0, T1, T2 and the overlap is one gene.

    """
    conn = duckdb.connect()
    for view in ("pert_a", "pert_b"):
        conn.execute(
            f"CREATE TABLE {view} (sample_id INTEGER, regulator_locus_tag VARCHAR,"
            " target_locus_tag VARCHAR, effect DOUBLE)"
        )
    conn.executemany(
        "INSERT INTO pert_a VALUES (?, ?, ?, ?)",
        [(1, "R", "T0", 5.0), (1, "R", "T0", 4.5)]
        + [(1, "R", f"T{i}", float(4 - i)) for i in range(1, 5)],
    )
    conn.executemany(
        "INSERT INTO pert_b VALUES (?, ?, ?, ?)",
        [(1, "R", "T0", 10.0), (1, "R", "T7", 9.0), (1, "R", "T8", 8.0)]
        + [(1, "R", f"T{i}", float(4 - i)) for i in range(1, 5)],
    )
    return conn


def _run(comparison_type: str) -> pd.DataFrame:
    sql, params = agreement_pair_select_sql(
        view_a="pert_a",
        hf_repo_a="R",
        hf_config_a="a",
        sample_col_a="sample_id",
        rank_col_a="effect",
        rank_asc_a=False,
        view_b="pert_b",
        hf_repo_b="R",
        hf_config_b="b",
        sample_col_b="sample_id",
        rank_col_b="effect",
        rank_asc_b=False,
        comparison_type=comparison_type,
        top_n_values=(3,),
    )
    return _conn().execute(sql, params).df()


def test_perturbation_duplicate_probe_counts_once() -> None:
    out = _run("perturbation")
    assert int(out["n_a"].iloc[0]) == 3
    assert (
        int(out["n_intersect"].iloc[0]) == 1
    )  # T0 only; 2 if its second probe counted


def test_binding_comparison_is_left_alone() -> None:
    out = _run("binding")
    assert int(out["n_intersect"].iloc[0]) == 2  # no collapsing: T0 counted twice
