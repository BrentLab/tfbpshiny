"""
Per-dataset facts shared by the materializer and the app.

Pure constants, no imports from the rest of the package, so both ``materialize/`` and
``modules/`` can depend on it without a cycle. A value that the build writes and the
app reads back has to be the same object on both sides, so it is declared once, here.

What stays elsewhere: app policy such as ``DEFAULT_DATASET_FILTERS`` and the preset
threshold tables (``utils/vdb_init.py``), and per-figure dataset orderings
(``modules/figures/queries.py``), which are presentation choices rather than facts about
the data.

"""

from __future__ import annotations

from dataclasses import dataclass

# ---------------------------------------------------------------------------
# Measurement columns
# ---------------------------------------------------------------------------

#: Binding dataset -> (score column, p-value column). An empty string means the
#: dataset has no such column. Used for the correlation table; the top-N ranking
#: columns live in ``materialize/comparison/topn.py::BINDING_TOPN_CONFIGS`` because they
#: carry per-dataset ranking rules (direction, blacklist, dedup) as well.
BINDING_DATASET_COLUMNS: dict[str, tuple[str, str]] = {
    "callingcards_kang": ("callingcards_enrichment", "poisson_pval"),
    "callingcards_mindel": ("callingcards_enrichment", "poisson_pval"),
    "callingcards_500bp": ("callingcards_enrichment", "poisson_pval"),
    "callingcards_intergenic": ("callingcards_enrichment", "poisson_pval"),
    "harbison": ("effect", "pvalue"),
    "rossi": ("enrichment", "poisson_pval"),
    "rossi_mindel": ("enrichment", "poisson_pval"),
    "rossi_500bp": ("enrichment", "poisson_pval"),
    "rossi_intergenic": ("enrichment", "poisson_pval"),
    "chec_m2025": ("enrichment", "poisson_pval"),
    "chec_m2025_mindel": ("enrichment", "poisson_pval"),
    "chec_m2025_500bp": ("enrichment", "poisson_pval"),
    "chec_m2025_intergenic": ("enrichment", "poisson_pval"),
}

#: Perturbation dataset -> (effect column, p-value column) that define *responsive*.
#: An empty string means the dataset publishes no p-value, so only the effect
#: threshold applies. These are the columns ``topn_results`` was scored on and the
#: ones the responsiveness-preset labels name.
#:
#: Every p-value used here is already FDR-adjusted, whatever the column is called.
#: degron uses ``padj`` (DESeq2, Benjamini-Hochberg). kemmeren's ``pval`` is the limma
#: p-value after Benjamini-Hochberg correction within each sample (the authors' GEO
#: records say "P-values are Benjamini-Hochberg FDR corrected"; in the data, only 0.3%
#: of genes in non-responsive mutants have p < 0.05 and most are > 0.9, which raw
#: p-values would not give). hu_reimand's ``pval`` is FDR-adjusted across the whole
#: array dataset (its dataset card says so). hackett keeps
#: ``log2_shrunken_timecourses``: that is the column the authors call a response, even
#: though it is 95% exactly zero (see :data:`PERTURBATION_CORRELATION_COLUMNS`).
PERTURBATION_DATASET_COLUMNS: dict[str, tuple[str, str]] = {
    "degron": ("log2FoldChange", "padj"),
    "hughes_overexpression": ("mean_norm_log2fc", ""),
    "hughes_knockout": ("mean_norm_log2fc", ""),
    "kemmeren": ("Madj", "pval"),
    "hackett": ("log2_shrunken_timecourses", ""),
    "hu_reimand": ("effect", "pval"),
}

#: Perturbation columns used where a *ranking* or a *correlation* is wanted rather than
#: a responsiveness call: the ``correlations`` table and the agreement / target-set
#: rankings. Identical to :data:`PERTURBATION_DATASET_COLUMNS` except for hackett,
#: which ranks on ``log2_cleaned_ratio`` because correlating or ranking on a column
#: that is 95% exactly zero is close to meaningless.
PERTURBATION_CORRELATION_COLUMNS: dict[str, tuple[str, str]] = {
    **PERTURBATION_DATASET_COLUMNS,
    "hackett": ("log2_cleaned_ratio", ""),
}

# ---------------------------------------------------------------------------
# Promoter sets and binding methods
# ---------------------------------------------------------------------------

#: Promoter sets that define a fixed, re-quantifiable upstream window, in display
#: order. ``'peaks'`` (the original authors' peak calls, no fixed window) and
#: ``'array'`` (Harbison's microarray probes) exist in the ``promoter_sets`` table but
#: are deliberately not levels: they cannot be compared across methods.
PROMOTER_SET_LEVELS: tuple[str, ...] = ("kang", "mindel", "500bp", "intergenic")

#: The two binding methods, in display order, matching
#: ``binding_methods.binding_method_id``.
METHOD_LEVELS: tuple[str, ...] = ("promoter_enrichment", "peak_calling")


@dataclass(frozen=True)
class Vocab:
    """
    One promoter set or binding method, as the app presents it.

    :param display_name: Label shown in the UI and written to the registry tables.
    :param color: Series colour where the entry is a plot axis, or ``None``.
    :param reference: URL of the publication that defines it, or ``None``.
    :param region_set: Name of the labretriever ``genome_resources`` region set this
        promoter set corresponds to; ``materialize`` takes the description from it.
    :param description: Used only where there is no region set to describe it.

    """

    display_name: str
    color: str | None = None
    reference: str | None = None
    region_set: str | None = None
    description: str | None = None


#: Every promoter set a binding dataset's ``promoter_set`` tag may name. The comparable
#: windows (:data:`PROMOTER_SET_LEVELS`) correspond to labretriever region sets, which
#: hold their descriptions; ``peaks`` and ``array`` are not windows and say so here.
PROMOTER_SETS: dict[str, Vocab] = {
    "kang": Vocab(
        "700bp Truncated",
        color="#377EB8",
        reference="https://doi.org/10.1101/gr.259655.119",
        region_set="700bp Truncated",
    ),
    "mindel": Vocab(
        "700bp Extended",
        color="#4DAF4A",
        reference="https://doi.org/10.1101/2025.10.12.681120",
        region_set="700bp Extended",
    ),
    "500bp": Vocab("500bp", color="#984EA3", region_set="start_codon_500bp"),
    "intergenic": Vocab("Intergenic", color="#FF7F00", region_set="intergenic"),
    "peaks": Vocab(
        "Peaks",
        description=(
            "Regions as called by the original authors' peak-calling pipeline; not"
            " a fixed promoter window."
        ),
    ),
    "array": Vocab(
        "Array Probes",
        description=(
            "Regions fixed by the ChIP-chip microarray platform. Not a promoter window"
            " and not re-quantifiable over one: the source ships per-target binding"
            " ratios with no underlying signal track to re-summarise."
        ),
    ),
}

#: Every binding method a binding dataset's ``binding_method`` tag may name.
BINDING_METHODS: dict[str, Vocab] = {
    "promoter_enrichment": Vocab("Promoter Enrichment", color="#4DBBD5"),
    "peak_calling": Vocab("Peak Calling", color="#E64B35"),
}

assert set(PROMOTER_SET_LEVELS) <= set(PROMOTER_SETS)
assert set(METHOD_LEVELS) == set(BINDING_METHODS)

# ---------------------------------------------------------------------------
# Top-N analysis
# ---------------------------------------------------------------------------

#: Sentinel ``top_n`` meaning "every bound target, no rank cutoff". Rows at this value
#: hold the authors' own binding call (peak datasets) or the named p-value threshold
#: (Harbison, Calling Cards) used by the authors'-threshold figure.
TOP_N_ALL = 0

#: Rank cutoffs materialized into ``topn_results``. The UI selectors offer exactly
#: these, so the build and the app cannot drift apart.
TOP_N_CHOICES: tuple[int, ...] = (10, 25, 50, 75, 100)

#: Cutoff pre-selected in the UI. Must be a member of :data:`TOP_N_CHOICES`.
DEFAULT_TOP_N = 25

#: Cutoff the Figures tab pre-selects (its figures lead with the 10 most strongly bound
#: targets). The other pages keep :data:`DEFAULT_TOP_N`.
FIGURES_DEFAULT_TOP_N = 10

assert DEFAULT_TOP_N in TOP_N_CHOICES
assert FIGURES_DEFAULT_TOP_N in TOP_N_CHOICES

#: Names of the responsiveness presets, in the order the UI lists them. The threshold
#: tables themselves are ``utils.vdb_init.DEFAULT_RESPONSIVENESS_PRESETS``; the build
#: materializes a ``topn_results`` row for every pair a preset resolves to.
PRESET_NAMES: tuple[str, ...] = ("Relaxed", "Stringent")

#: Preset pre-selected in the Comparison module. Must be a member of
#: :data:`PRESET_NAMES`.
DEFAULT_PRESET = "Relaxed"

assert DEFAULT_PRESET in PRESET_NAMES

# ---------------------------------------------------------------------------
# Agreement and DTO
# ---------------------------------------------------------------------------

#: Yeast gene universe for the random-overlap expectation of two top-N sets,
#: ``(N / GENE_UNIVERSE) * N``. Applied at query time, so it can be revisited without
#: a rebuild.
GENE_UNIVERSE = 6000

#: Empirical DTO p-value below which a regulator counts as DTO-significant.
DTO_PVALUE_THRESHOLD = 0.01

# ---------------------------------------------------------------------------
# Dataset groups the analyses and figures are built over
# ---------------------------------------------------------------------------

#: The promoter-enrichment primaries quantified over the 500bp start-codon window:
#: the one promoter definition every re-quantified assay shares, so comparing them
#: compares assays rather than promoter definitions. These are the assay primaries
#: figures 7 and 8 resolve their per-promoter-set variants from (see
#: :func:`figure_method`); the other figures draw
#: :data:`FIGURE_MODULE_DEFAULT_BINDING_DATASETS`.
PROMOTER_ENRICHMENT_500BP: tuple[str, ...] = (
    "callingcards_500bp",
    "rossi_500bp",
    "chec_m2025_500bp",
)

#: The binding datasets the Figures tab draws (figures 1, 2, 4, 5, 6 and 10): promoter
#: enrichment for Calling Cards, ChIP-exo and ChEC-seq, all over the 500bp start-codon
#: window and all ranked by -log Poisson p-value (2026-11-30; they were ChIP-exo and
#: ChEC-seq peak calling before, until the method comparison showed promoter enrichment
#: ranked this way is at least as predictive of perturbation response). The authors' own
#: peak calls remain available as the "bound" definition of the authors'-criteria
#: figure. Figures 3 and 9 choose their own datasets, and figures 7 and 8 resolve
#: variants per promoter set from :data:`PROMOTER_ENRICHMENT_500BP`'s primaries.
FIGURE_MODULE_DEFAULT_BINDING_DATASETS: tuple[str, ...] = PROMOTER_ENRICHMENT_500BP

#: The headline perturbation datasets, in display order.
HEADLINE_PERTURBATION: tuple[str, ...] = ("kemmeren", "hackett", "degron")

#: Assay primaries with both a promoter-enrichment and a promoter-set-matched
#: peak-calling arm. Calling Cards has no peak-calling arm; Harbison's regions are
#: microarray probes with no re-quantifiable window.
METHOD_COMPARISON_ASSAYS: tuple[str, ...] = ("rossi_500bp", "chec_m2025_500bp")


def figure_method(primary: str) -> str:
    """
    Binding method the Figures tab uses for an assay primary in figures 7 and 8.

    :param primary: Assay primary db_name, e.g. ``'rossi_500bp'``.
    :returns: ``'promoter_enrichment'`` for every assay (it was peak calling for the
        assays that have a peak-calling arm until 2026-11-30; see
        :data:`FIGURE_MODULE_DEFAULT_BINDING_DATASETS`).

    """
    return "promoter_enrichment"


# ---------------------------------------------------------------------------
# Database schema
# ---------------------------------------------------------------------------

#: Version of the materialized database's table layout. ``tfbpshiny materialize``
#: stamps it into the ``schema_version`` table and the app compares the stamp with this
#: constant at startup (``utils.schema_check``); a database built at a different version
#: is reported on every page and the figures refuse to draw from it. Bump it whenever a
#: table the app reads changes shape, and record what changed in ``CHANGELOG.md``.
SCHEMA_VERSION = 4

__all__ = [
    "BINDING_METHODS",
    "PROMOTER_SETS",
    "Vocab",
    "SCHEMA_VERSION",
    "FIGURE_MODULE_DEFAULT_BINDING_DATASETS",
    "figure_method",
    "HEADLINE_PERTURBATION",
    "METHOD_COMPARISON_ASSAYS",
    "PROMOTER_ENRICHMENT_500BP",
    "BINDING_DATASET_COLUMNS",
    "PERTURBATION_DATASET_COLUMNS",
    "PERTURBATION_CORRELATION_COLUMNS",
    "PROMOTER_SET_LEVELS",
    "METHOD_LEVELS",
    "TOP_N_ALL",
    "TOP_N_CHOICES",
    "DEFAULT_TOP_N",
    "FIGURES_DEFAULT_TOP_N",
    "PRESET_NAMES",
    "DEFAULT_PRESET",
    "GENE_UNIVERSE",
    "DTO_PVALUE_THRESHOLD",
]
