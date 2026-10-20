"""Histogramme de la répartition des taux de morts."""

import pandas as pd
import plotly.express as px
from plotly.graph_objects import Figure


def creer_histogramme(
    communes: pd.DataFrame, taux_national: float | None = None
) -> Figure:
    """Montre comment les communes se répartissent selon leur taux."""
    figure = px.histogram(
        communes,
        x="taux",
        nbins=50,
        # La traîne jusqu'à 180 (des hameaux) écraserait le reste
        range_x=(0, 120),
        labels={"taux": "Morts pour 1 000 habitants"},
        title="Répartition des communes selon leur taux de morts",
        color_discrete_sequence=["#b2182b"],
    )
    figure.update_layout(
        yaxis_title="Nombre de communes", bargap=0.05, margin={"t": 80}
    )
    if taux_national is not None:
        figure.add_vline(
            x=taux_national,
            line_dash="dash",
            annotation_text=f"France : {taux_national:.1f}",
        )
    return figure
