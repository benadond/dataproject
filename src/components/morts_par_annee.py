"""Diagramme en barres des morts pour la France année par année."""

import pandas as pd
import plotly.express as px
from plotly.graph_objects import Figure

from src.utils.common_functions import morts_par_annee


def creer_morts_par_annee(soldats: pd.DataFrame) -> Figure:
    """Montre en quelle année de la guerre les soldats sont morts."""
    figure = px.bar(
        morts_par_annee(soldats),
        x="annee",
        y="morts",
        text_auto=",.0f",
        labels={"annee": "Année du décès", "morts": "Morts pour la France"},
        title="Morts pour la France par année de décès",
        color_discrete_sequence=["#b2182b"],
    )
    figure.update_traces(textposition="outside", cliponaxis=False)
    figure.update_layout(xaxis={"dtick": 1}, separators=", ")
    return figure
