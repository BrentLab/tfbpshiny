"""Which column each binding dataset is ranked on for the top-N analyses."""

from __future__ import annotations

import pytest

from tfbpshiny.materialize.comparison.topn import BINDING_TOPN_CONFIGS

PROMOTER_ENRICHMENT = [
    "callingcards_kang",
    "callingcards_mindel",
    "callingcards_500bp",
    "callingcards_intergenic",
    "chec_m2025",
    "chec_m2025_mindel",
    "chec_m2025_500bp",
    "chec_m2025_intergenic",
    "rossi",
    "rossi_mindel",
    "rossi_500bp",
    "rossi_intergenic",
]


@pytest.mark.parametrize("db", PROMOTER_ENRICHMENT)
def test_promoter_enrichment_and_calling_cards_are_ranked_by_log_poisson_p_value(
    db: str,
) -> None:
    """Log scale, so it stays finite where the linear p-value underflows to 0; ascending
    because a more negative log p-value is more significant."""
    cfg = BINDING_TOPN_CONFIGS[db]
    assert cfg["rank_col"] == "log_poisson_pval"
    assert cfg["rank_asc"] is True


@pytest.mark.parametrize(
    "db, col",
    [
        ("rossi_peaks_500bp", "max_score"),
        ("chec_m2025_peaks_500bp", "max_score"),
        ("harbison", "pvalue"),
    ],
)
def test_other_binding_datasets_keep_their_ranking(db: str, col: str) -> None:
    assert BINDING_TOPN_CONFIGS[db]["rank_col"] == col
