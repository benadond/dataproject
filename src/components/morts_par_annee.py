"""Diagramme en barres des morts pour la France année par année."""

import pandas as pd
import plotly.express as px
from plotly.graph_objects import Figure

from src.components.theme import GARANCE, THEME
from src.utils.common_functions import morts_par_annee


def creer_morts_par_annee(soldats: pd.DataFrame) -> Figure:
    """Crée le diagramme en barres des morts pour la France par année.

    Args:
        soldats (pd.DataFrame): Données individuelles des soldats.

    Returns:
        Figure: Graphique Plotly des morts selon l'année de décès.
    """
    figure = px.bar(
        morts_par_annee(soldats),
        x="annee",
        y="morts",
        text_auto=",.0f",
        labels={
            "annee": "Année du décès",
            "morts": "Morts pour la France",
        },
        color_discrete_sequence=[GARANCE],
        template=THEME,
    )
    figure.update_traces(
        cliponaxis=False,
        textposition="outside",
        hovertemplate=(
            "<b>%{x}</b><br>%{y:,} Morts pour la France<extra></extra>"
        ),
    )
    figure.update_layout(xaxis={"dtick": 1}, separators=", ")
    return figure
