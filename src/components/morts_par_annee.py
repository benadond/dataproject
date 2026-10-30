"""Diagramme en barres des morts pour la France année par année."""

import pandas as pd
import plotly.express as px
from plotly.graph_objects import Figure

from src.components.theme import GARANCE, THEME
from src.utils.common_functions import morts_par_annee


def creer_morts_par_annee(soldats: pd.DataFrame) -> Figure:
    """Montre en quelle année de la guerre les soldats sont morts."""
    figure = px.bar(
        morts_par_annee(soldats),
        x="annee",
        y="morts",
        text_auto=",",
        labels={"annee": "Année du décès", "morts": "Morts pour la France"},
        color_discrete_sequence=[GARANCE],
        template=THEME,
    )
    figure.update_traces(
        textposition="outside",
        cliponaxis=False,
        hovertemplate="<b>%{x}</b><br>%{y:,} morts<extra></extra>",
    )
    figure.update_layout(xaxis={"dtick": 1, "title": None})
    return figure
