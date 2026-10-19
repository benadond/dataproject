"""Diagramme en barres : le monde rural a-t-il été plus touché ?"""

import pandas as pd
import plotly.express as px
from plotly.graph_objects import Figure

from src.utils.common_functions import taux_par_tranche


def creer_barres_tranches(communes: pd.DataFrame) -> Figure:
    """Compare le taux de morts des villages, des bourgs et des villes."""
    figure = px.bar(
        taux_par_tranche(communes),
        x="tranche",
        y="taux",
        text_auto=".1f",
        hover_data={"communes": ":,", "morts": ":,", "habitants": ":,"},
        labels={
            "tranche": "Taille de la commune en 1911",
            "taux": "Morts pour 1 000 habitants",
            "communes": "Communes",
            "morts": "Morts pour la France",
            "habitants": "Habitants en 1911",
        },
        title="Taux de morts selon la taille de la commune",
        color_discrete_sequence=["#b2182b"],
    )
    figure.update_traces(textposition="outside", cliponaxis=False)
    return figure
