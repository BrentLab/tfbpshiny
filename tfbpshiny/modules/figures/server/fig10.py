"""Figure 10: targets shared between two datasets within the top N."""

from __future__ import annotations

from typing import Any

from shiny import render, ui

from tfbpshiny.components import empty_state
from tfbpshiny.modules.figures.plots import (
    DTO_VENN_COLORS,
    dto_venn_figure,
    shared_targets_box_figure,
)
from tfbpshiny.modules.figures.queries import fetch_shared_targets, fetch_target_sets
from tfbpshiny.modules.figures.server.context import (
    AGREEMENT_HEADINGS,
    TWO_PANEL_ROW,
    FiguresContext,
)
from tfbpshiny.modules.figures.server.shared import Shared
from tfbpshiny.utils.figure import (
    figure_html,
    matplotlib_svg_html,
)
from tfbpshiny.utils.inputs import read_input
from tfbpshiny.utils.perf import perf


#: File-name prefix of each comparison type's Venn: Figure 2A is the binding one; the
#: perturbation Venn is not in the manuscript.
_VENN_PREFIX = {"binding": "Fig2A", "perturbation": "Fig2"}


def _boxes_prefix(ctype: str, top_n: int) -> str:
    """
    File-name prefix of the shared-targets box plot: Figure 2B for binding datasets,
    and for perturbation datasets 2F (top 10) or 2G (top 50).
    """
    if ctype == "binding":
        return "Fig2B"
    return {10: "Fig2F", 50: "Fig2G"}.get(top_n, "Fig2F-G")


def register_fig10(
    input: Any, session: Any, ctx: FiguresContext, shared: Shared
) -> None:
    """
    Register the two shared-target outputs of figure 10.

    :param input: Shiny input object of the figures module.
    :param session: Module session.
    :param ctx: Per-session context.
    :param shared: Shared reactives.

    """
    conn = ctx.conn

    def _shared_datasets(ctype: str) -> list[str]:
        """
        Datasets figure 10 compares, matching figure 6's defaults so pair labels and
        colours agree between the two.

        Binding is the three 500bp figure datasets; perturbation is the
        three headline datasets.

        :param ctype: ``'binding'`` or ``'perturbation'``.
        :returns: db_names present in the agreement table's registry.

        """
        available = ctx.agreement_choices.get(ctype, {})
        return [d for d in ctx.agreement_defaults[ctype] if d in available]

    def _fig_shared_targets_block(ctype: str) -> ui.Tag:
        """
        One figure-10 row: the featured TF's Venn on the left, the distribution of
        shared targets across TFs on the right -- the same order as figure 6.

        Both read ``topn_target_sets`` at the sidebar's Top N, under the app's
        dataset filters, so they describe the same samples.

        :param ctype: ``'binding'`` or ``'perturbation'``.

        """
        heading = AGREEMENT_HEADINGS[ctype]
        if not ctx.schema_current:
            return ctx.needs_rebuild("The top-N target sets")
        datasets = _shared_datasets(ctype)
        top_n = shared.read_top_n()
        filters = ctx.dataset_filters()
        tf = read_input(input, "featured_tf", "", str)
        # Same Venn style as Figures 1K-M: red, green, blue circles in dataset order.
        palette = {
            ctx.labels.get(d, d): c for d, c in zip(datasets, DTO_VENN_COLORS)
        }
        panels = []
        sets = fetch_target_sets(conn, datasets, tf, top_n, filters) if tf else {}
        if any(sets.values()):
            mpl_fig, _ = dto_venn_figure(
                sets,
                ctx.labels,
                datasets,
                title=f"{heading}: {ctx.reg_symbols.get(tf, tf)}, top {top_n}",
                colors=palette,
                labels_around=True,
                figsize=(3.4, 3.2),  # fits a 285-wide column in Figure 2
            )
            panels.append(
                ui.div(
                    matplotlib_svg_html(
                        mpl_fig,
                        alt=f"Top-{top_n} target Venn, {ctype}, {tf}",
                        filename=(
                            f"{_VENN_PREFIX[ctype]}_venn_{ctype}_{tf}_top{top_n}"
                        ),
                    ),
                    style="flex: 1 1 0; min-width: 380px;",
                )
            )
        df = fetch_shared_targets(conn, ctype, datasets, top_n, filters)
        if not df.empty:
            fig = shared_targets_box_figure(
                df, top_n=top_n, title=f"{heading}: all TFs"
            )
            panels.append(
                ui.div(
                    figure_html(
                        fig,
                        filename=(
                            f"{_boxes_prefix(ctype, top_n)}_shared_targets_{ctype}"
                            f"_top{top_n}"
                        ),
                    ),
                    style="flex: 1 1 0; min-width: 520px;",
                )
            )
        if not panels:
            return empty_state(
                ui.p(f"{heading}: no target sets for these datasets."),
            )
        return ui.div(TWO_PANEL_ROW, *panels)

    @render.ui
    def fig_shared_targets_binding() -> ui.Tag:
        """
        Featured-TF Venn and shared-target boxes, binding vs. binding.

        :trigger: ``input.featured_tf`` / ``input.box_top_n`` / ``dataset_filters``.

        """
        with perf(session.id, "figures.workspace", "fig_shared_targets_binding"):
            return _fig_shared_targets_block("binding")

    @render.ui
    def fig_shared_targets_perturbation() -> ui.Tag:
        """
        Featured-TF Venn and shared-target boxes, perturbation vs. perturbation.

        :trigger: ``input.featured_tf`` / ``input.box_top_n`` / ``dataset_filters``.

        """
        with perf(session.id, "figures.workspace", "fig_shared_targets_perturbation"):
            return _fig_shared_targets_block("perturbation")


__all__ = ["register_fig10"]
