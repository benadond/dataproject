"""Histogramme de la répartition des taux de morts."""

import pandas as pd
import plotly.express as px
from plotly.graph_objects import Figure


def creer_histogramme(communes: pd.DataFrame) -> Figure:
    """Montre comment les communes se répartissent selon leur taux."""
    figure = px.histogram(
        communes,
        x="taux",
        nbins=50,
        labels={"taux": "Morts pour 1 000 habitants"},
        title="Répartition des communes selon leur taux de morts",
    )
    figure.update_layout(yaxis_title="Nombre de communes", bargap=0.05)
    return figure
