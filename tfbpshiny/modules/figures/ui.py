"""UI for the Figures page."""

from __future__ import annotations

from shiny import module, ui

from tfbpshiny.components import sidebar_label, sidebar_text, workspace_heading
from tfbpshiny.datasets import FIGURES_DEFAULT_TOP_N, PRESET_NAMES, TOP_N_CHOICES
from tfbpshiny.modules.figures.plots import (
    DTO_VENN_LAYOUT_COST_BASED,
    DTO_VENN_LAYOUT_DEFAULT,
)
from tfbpshiny.modules.figures.queries import (
    AGREEMENT_HALF_LIFE_DEFAULT,
    AGREEMENT_HALF_LIFE_MAX,
    AGREEMENT_HALF_LIFE_MIN,
    AGREEMENT_HALF_LIFE_STEP,
)

#: Preset the figures open on. Stringent, unlike the Comparison page: the figures
#: reproduce the publication, which uses each dataset's own criteria.
FIGURES_DEFAULT_PRESET = "Stringent"

#: Tooltip for each responsiveness preset, keyed by name.
_PRESET_HELP: dict[str, str] = {
    "Relaxed": "Uniform |effect| > 0 and p <= 0.05.",
    "Stringent": (
        "|effect| > 0.77 (log2(1.7)) and p <= 0.05 on each dataset's own"
        " effect and p-value columns (padj for degron); effect only for"
        " datasets with no p-value."
    ),
}

#: Static Figure 3 panels served from ``www/fig3/``: (file stem, alt text).
_FIG3_PANELS: tuple[tuple[str, str], ...] = (
    (
        "Fig3A_promoter_decision",
        "Figure 3A: odds ratio of each promoter definition vs. 500 bp",
    ),
    (
        "Fig3B_method_decision",
        "Figure 3B: odds ratio of promoter enrichment vs. peak calling at 500 bp",
    ),
    (
        "Fig3C_assay_decision",
        "Figure 3C: odds ratio of ChEC-seq vs. ChIP-exo at 500 bp",
    ),
)

assert FIGURES_DEFAULT_PRESET in PRESET_NAMES
assert set(_PRESET_HELP) == set(PRESET_NAMES)


def _rank_response_intro() -> ui.TagList:
    """Heading and description of figure 1, which the all-TFs view replaces."""
    return ui.TagList(
        workspace_heading(
            "Figure 1B-D: Fraction of most strongly bound promoters that respond to"
            " perturbation of the selected TF."
        ),
        sidebar_text(
            ui.p(
                "Percent of top-N binding targets that are transcriptionally"
                " responsive, as a function of N. One panel per perturbation"
                " dataset, one line per binding dataset. Lower ranks generally"
                " correspond to lower response rates."
            ),
            ui.p(
                ui.tags.em(
                    "The x axis is the number of targets actually summarised,"
                    " not the nominal cutoff: a group of tied targets is in the"
                    " top N only if its average rank is within N, so a group can"
                    " carry the count past N or leave it short."
                )
            ),
            ui.p(
                ui.tags.strong("A line may show fewer than five points."),
                " When many targets tie at the top, a cutoff can fall inside the"
                " tie group without reaching its average rank, and that cutoff"
                " then has no point; later cutoffs that include the whole group"
                " return the same set and collapse to a single point. Calling"
                " Cards is the usual cause: its Poisson p-values underflow to"
                " exactly 0 for the most strongly bound targets, so those targets"
                " are indistinguishable by rank. CBF1 is the extreme case — 87 of"
                " its targets share a p-value of 0 (average rank 44), so the"
                " top-10 and top-25 cutoffs have no point, and the top-50, 75 and"
                " 100 cutoffs all return the same 87 targets and plot as one"
                " point. Across all Calling Cards samples the median tie at the"
                " top is only 3 targets, so most regulators are unaffected.",
            ),
            ui.p(
                ui.tags.em(
                    "This affects the underlying top-N analysis too, not just"
                    " this figure: where a tie is large, a nominal top 25 may be"
                    " a shorter list than the other datasets', so read that"
                    " line's response rate as being measured over a different-"
                    " sized set."
                )
            ),
        ),
    )


@module.ui
def figures_ui() -> ui.Tag:
    return ui.layout_sidebar(
        ui.sidebar(
            ui.h2("Figures"),
            ui.output_ui("tf_selector"),
            sidebar_label("Responsiveness"),
            ui.input_radio_buttons(
                "scoring",
                label=None,
                choices={
                    name: ui.tooltip(
                        ui.span(name), _PRESET_HELP[name], placement="right"
                    )
                    for name in PRESET_NAMES
                },
                selected=FIGURES_DEFAULT_PRESET,
            ),
            sidebar_label("Top N"),
            ui.input_radio_buttons(
                "box_top_n",
                label=None,
                choices={str(n): str(n) for n in TOP_N_CHOICES},
                selected=str(FIGURES_DEFAULT_TOP_N),
                inline=True,
            ),
            id="figures_sidebar",
            width=320,
            open="open",
        ),
        # Figures recompute from the database on demand; some take a moment.
        ui.busy_indicators.use(spinners=True, pulse=True),
        ui.div(
            {"class": "workspace-centered"},
            workspace_heading("Figures"),
            sidebar_text(
                ui.p(
                    "Publication figures computed live from the materialized"
                    " database. Each figure states the TF set it is drawn over;"
                    " those sets are intersections, so they are smaller than any"
                    " single dataset."
                ),
            ),
            ui.output_ui("figure_status"),
            *_rank_response_intro(),
            ui.output_ui("fig_rank_response"),
            workspace_heading(
                "Figure 1E-G: Distribution across TFs of the percentage of most"
                " strongly bound promoters that respond to perturbation of the TF."
            ),
            sidebar_text(
                ui.p(
                    "Distribution across TFs of the percent responsive among the"
                    " top-N binding targets. One panel per perturbation dataset,"
                    " one box per binding dataset. Points are outliers only."
                ),
                ui.p(
                    ui.tags.em(
                        "The Responsiveness selector changes what counts as"
                        " responsive. Stringent also requires |effect| > 0.77, so its"
                        " boxes sit well below Relaxed's."
                    )
                ),
            ),
            ui.output_ui("fig_topn_boxes"),
            workspace_heading(
                "Supplemental Figure S3: Response rate and number of bound targets"
                " when binding is defined by each dataset's authors' threshold."
            ),
            sidebar_text(
                ui.p(
                    "For each binding dataset, the response rate over every bound"
                    " target alongside the number of bound targets per TF. Bound"
                    " means the authors' own peak call for Rossi and Mahendrawada,"
                    " and a p-value threshold for the two datasets that only report"
                    " one. A tighter threshold shows as a higher response rate with"
                    " fewer targets."
                ),
                ui.p(
                    ui.tags.em(
                        "ChIP-chip uses p <= 0.001 (YPD samples) and Calling Cards a"
                        " Poisson p-value < 1e-4; both thresholds were chosen for this"
                        " figure rather than published as a binary call by the"
                        " authors."
                    )
                ),
            ),
            ui.output_ui("fig_authors_bound"),
            workspace_heading(
                "Figure 1H-J: Percentage of TFs whose binding data show a significant"
                " relationship with perturbation response (DTO empirical p <= 0.01)."
            ),
            sidebar_text(
                ui.p(
                    "Percent of TFs shared by a binding and perturbation dataset"
                    " whose bound and responsive target sets overlap more than"
                    " chance (DTO empirical p < 0.01). The label above each bar"
                    " is that percentage's raw counts, DTO-significant TFs over"
                    " shared TFs."
                ),
            ),
            ui.output_ui("fig_dto_bars"),
            workspace_heading(
                "Figure 1K-M: Overlap of the binding datasets in the TFs that are"
                " DTO-significant."
            ),
            sidebar_text(
                ui.p(
                    "How many TFs are DTO-significant in one, two or all three"
                    " binding datasets. Restricted to TFs shared by all three"
                    " binding datasets and the perturbation dataset, so the region"
                    " outside every circle is meaningful."
                ),
                ui.p(
                    ui.tags.em(
                        "Circle areas are only exactly proportional to set sizes"
                        " when a valid three-circle arrangement exists for them --"
                        " it does not always. 'Cost-based' trades that exactness"
                        " for robustness: it stays approximately proportional on"
                        " sizes the default layout cannot represent exactly,"
                        " instead of falling back to equal circles."
                    )
                ),
            ),
            ui.input_radio_buttons(
                "dto_venn_layout",
                label=None,
                choices={
                    DTO_VENN_LAYOUT_DEFAULT: "Default",
                    DTO_VENN_LAYOUT_COST_BASED: "Cost-based (proportional)",
                },
                selected=DTO_VENN_LAYOUT_DEFAULT,
                inline=True,
            ),
            ui.output_ui("fig_dto_venn"),
            workspace_heading(
                "Figure 2A,B,F,G: Top-N targets shared between datasets, for the"
                " selected TF (A) and across all TFs (B, F, G)."
            ),
            sidebar_text(
                ui.p(
                    "The targets each dataset ranks in its top N (the Top N"
                    " selector), for the selected TF as a Venn diagram on the left"
                    " and, on the right, the distribution across TFs of how many"
                    " targets each pair of datasets has in common. This is the raw"
                    " overlap behind Figures 2C-E and 2H, which reports it as enrichment over"
                    " chance, and each pair keeps its colour there."
                ),
                ui.p(
                    ui.tags.strong("Manuscript panels. "),
                    "With the default Top N of 10, the binding row gives panels A"
                    " (Venn, selected TF) and B (box plot), and the perturbation"
                    " row's box plot gives panel F. Choose Top N = 50 to get panel"
                    " G. The perturbation Venn is not in the manuscript.",
                ),
                ui.p(
                    ui.tags.em(
                        "Binding datasets are the 500bp Calling Cards, ChIP-exo and"
                        " ChEC-seq promoter enrichment, ranked by -log Poisson"
                        " p-value. Samples"
                        " follow the dataset filters, which by default leave one"
                        " sample per TF in each dataset."
                    )
                ),
            ),
            ui.output_ui("fig_shared_targets_binding"),
            ui.output_ui("fig_shared_targets_perturbation"),
            workspace_heading(
                "Figure 2C,D,E,H: Agreement among datasets of the same type:"
                " enrichment of top-N overlap for the selected TF (C) and weighted"
                " across TFs (D, E, H)."
            ),
            sidebar_text(
                ui.p(
                    "How much two datasets of the same type agree, measured as the"
                    " overlap of their top-N target sets against the overlap chance"
                    " would give. Zero means no better than chance."
                ),
                ui.p(
                    ui.tags.strong("Manuscript panels. "),
                    "With the default half-life of 10, the binding row gives panels"
                    " C (curve, selected TF) and D (box plot), and the perturbation"
                    " row's box plot gives panel H. Set the binding half-life slider"
                    " to 50 to get panel E. The perturbation curve is not in the"
                    " manuscript.",
                ),
                ui.p(
                    ui.tags.em(
                        "By default, every binding series compares each assay's 500"
                        " bp promoter-window variant (promoter enrichment for all"
                        " three assays), so series are named after the"
                        ' experimental method alone (e.g. "ChIP-exo"). A series only'
                        " names its promoter set when it isn't 500bp -- picking 700bp Truncated,"
                        " 700bp Extended or Intergenic below."
                    )
                ),
                ui.p(
                    ui.tags.em(
                        "Each TF's curve is collapsed to one number by weighting"
                        " each cutoff exponentially, so the top of the ranking"
                        " dominates. The half-life below is how far N has to rise"
                        " for a cutoff's influence to halve: small values judge the"
                        " datasets on their very top targets, large values weight"
                        " the whole range almost evenly. Binding and perturbation"
                        " get separate sliders, since the two are ranked on"
                        " different quantities and need not decay at the same"
                        " rate. The solid grey line on each curve panel"
                        " illustrates that panel's weight on its own right-hand"
                        " scale -- it does not change the enrichment curves,"
                        " only the box plot's weighted mean. Perturbation"
                        " datasets are ranked by absolute effect, so knockout and"
                        " overexpression are comparable."
                    )
                ),
            ),
            # Collapsed by default: the default selection answers the figure's
            # headline question, and 21 binding checkboxes would otherwise dominate
            # the section. Opening it is how a reader compares promoter definitions
            # or calling methods instead of assays.
            ui.accordion(
                ui.accordion_panel(
                    "Choose datasets to compare",
                    sidebar_text(
                        ui.p(
                            "Every pair among the selected datasets is drawn. Pick"
                            " one promoter definition across assays to compare"
                            " assays; pick several definitions of one assay to"
                            " compare promoter definitions; pick an assay's"
                            " enrichment and peak rows to compare calling methods."
                            " Mixing more than one of those at a time gives pairs"
                            " that differ in two ways at once and cannot be"
                            " attributed to either."
                        ),
                        ui.p(
                            ui.tags.em(
                                "The authors' original peak calls are not listed."
                                " Their regions come from the publication's own"
                                " pipeline rather than a fixed upstream window, so"
                                " any pair involving one differs in both the caller"
                                " and the region. The promoter-set-matched re-calls"
                                " (rows ending in 'peaks') carry the same"
                                " information against a defined window."
                            )
                        ),
                    ),
                    ui.output_ui("agreement_dataset_picker"),
                    value="agreement_datasets",
                ),
                id="agreement_accordion",
                open=False,
                multiple=False,
            ),
            # Each slider sits directly above the plot it controls, rather than both
            # stacked above both plots -- makes which slider affects which row
            # unambiguous.
            ui.div(
                ui.input_slider(
                    "agreement_half_life_binding",
                    "Binding weighting half-life (in units of N)",
                    min=AGREEMENT_HALF_LIFE_MIN,
                    max=AGREEMENT_HALF_LIFE_MAX,
                    value=AGREEMENT_HALF_LIFE_DEFAULT,
                    step=AGREEMENT_HALF_LIFE_STEP,
                    ticks=False,
                ),
                style="max-width: 420px; margin-bottom: 0.5rem;",
            ),
            ui.output_ui("fig_agreement_binding"),
            ui.div(
                ui.input_slider(
                    "agreement_half_life_perturbation",
                    "Perturbation weighting half-life (in units of N)",
                    min=AGREEMENT_HALF_LIFE_MIN,
                    max=AGREEMENT_HALF_LIFE_MAX,
                    value=AGREEMENT_HALF_LIFE_DEFAULT,
                    step=AGREEMENT_HALF_LIFE_STEP,
                    ticks=False,
                ),
                style="max-width: 420px; margin-top: 1.5rem; margin-bottom: 0.5rem;",
            ),
            ui.output_ui("fig_agreement_perturbation"),
            workspace_heading(
                "Figure 3A-C: Odds ratios for the response rate by promoter"
                " definition (A), binding method (B) and assay (C)."
            ),
            sidebar_text(
                ui.p(
                    "Static figure from the paper, not computed from the current"
                    " selections. A compares each promoter definition with the 500"
                    " bp window, B compares promoter enrichment with peak calling"
                    " at 500 bp, and C compares ChEC-seq with ChIP-exo at 500 bp"
                    " with promoter enrichment. Odds ratios are shown for top 10 to"
                    " top 100 targets."
                ),
            ),
            ui.div(
                *[
                    ui.tags.img(
                        src=f"fig3/{name}.svg",
                        alt=alt,
                        style="width: 100%; max-width: 1260px; height: auto;"
                        " display: block; margin-bottom: 1.5rem;",
                    )
                    for name, alt in _FIG3_PANELS
                ],
            ),
            workspace_heading(
                "Promoter definitions: distribution across TFs of the percentage of"
                " top-N targets that respond."
            ),
            sidebar_text(
                ui.p(
                    "Distribution across TFs of the top-N percent responsive, one"
                    " box per promoter set (700bp Truncated, 700bp Extended, 500bp,"
                    " Intergenic),"
                    " scored by promoter enrichment, ranked by -log Poisson p-value."
                    " Faceted by binding"
                    " dataset (rows) and perturbation dataset (columns) -- the same"
                    " comparison as the Comparison page's \"Compare Promoter"
                    ' Definitions" table, shown here as a distribution rather than'
                    " its median."
                ),
                ui.p(
                    ui.tags.em(
                        "TFs are the same for every box in a column: those shared"
                        " by Calling Cards, Rossi ChIP-exo, Mahendrawada ChEC-seq"
                        " and that column's perturbation dataset. The"
                        " Responsiveness and Top N selectors above change what"
                        " counts as responsive and which cutoff is shown."
                    )
                ),
            ),
            ui.output_ui("fig_promoter_boxes"),
            workspace_heading(
                "Peak calling vs. promoter enrichment: DTO significance."
            ),
            sidebar_text(
                ui.p(
                    "The 500bp promoter set is used throughout and the two bars per"
                    " cell are the binding method: promoter enrichment vs. peak"
                    " calling. Each bar is the percent of that (binding,"
                    " perturbation) pair's shared TFs whose bound and responsive"
                    " target sets overlap more than chance (DTO empirical"
                    " p < 0.01). The label above each bar gives the raw counts,"
                    " DTO-significant TFs over shared TFs."
                ),
                ui.p(
                    ui.tags.em(
                        "DTO is not sample-filtered, top-N or responsiveness-preset"
                        " dependent. It is a fixed, pre-computed empirical test,"
                        " the same one Figures 1H-M use. Each bar's TF population"
                        " is whatever DTO actually tested for that specific"
                        " (binding, perturbation) pair."
                    )
                ),
                ui.p(
                    ui.tags.em(
                        "Only Rossi ChIP-exo and Mahendrawada ChEC-seq have a"
                        " peak-calling arm -- Calling Cards does not, so it is"
                        " absent from this grid rather than shown empty."
                    )
                ),
            ),
            ui.output_ui("fig_method_boxes"),
        ),
    )


__all__ = ["figures_ui"]
