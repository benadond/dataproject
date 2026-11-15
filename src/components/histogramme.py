"""Histogramme de la répartition des taux de morts."""

import pandas as pd
import plotly.express as px
from plotly.graph_objects import Figure

from src.components.theme import BLEU_HORIZON, ENCRE, GARANCE, THEME


def creer_histogramme(
    communes: pd.DataFrame, taux_national: float | None = None
) -> Figure:
    """Montre comment les communes se répartissent selon leur taux.

    Args:
        communes (pd.DataFrame): Données agrégées des communes.
        taux_national (float | None): Taux national moyen pour la ligne repère.

    Returns:
        Figure: Histogramme Plotly avec distribution des taux de mortalité.
    """
    figure = px.histogram(
        communes,
        x="taux",
        nbins=50,
        # La traîne jusqu'à 180 (des hameaux) écraserait le reste
        range_x=(0, 120),
        labels={"taux": "Morts pour 1 000 habitants de 1911"},
        color_discrete_sequence=[GARANCE],
        template=THEME,
    )
    figure.update_traces(
        marker_opacity=0.85,
        hovertemplate="%{x} pour 1 000 hab.<br>%{y:,} communes<extra></extra>",
    )
    figure.update_layout(yaxis_title="Nombre de communes", bargap=0.08)
    if taux_national is not None:
        figure.add_vline(
            x=taux_national,
            line={"dash": "dot", "color": BLEU_HORIZON, "width": 2},
            annotation_text=f"France : {taux_national:.1f}".replace(".", ","),
            annotation_font={"color": ENCRE, "size": 12},
            annotation_position="top right",
        )
    return figure
