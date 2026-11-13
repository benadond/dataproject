"""Diagramme en barres : le monde rural a-t-il été plus touché ?"""

import pandas as pd
import plotly.express as px
from plotly.graph_objects import Figure

from src.components.theme import GARANCE, THEME
from src.utils.common_functions import taux_par_tranche


def creer_barres_tranches(communes: pd.DataFrame) -> Figure:
    """Compare le taux de morts des villages, des bourgs et des villes.

    Args:
        communes (pd.DataFrame): Données agrégées des communes.

    Returns:
        Figure: Diagramme en barres Plotly avec les 4 tranches de population.
    """
    figure = px.bar(
        taux_par_tranche(communes),
        x="tranche",
        y="taux",
        text_auto=".1f",
        hover_data={"communes": ":,", "morts": ":,", "habitants": ":,"},
        labels={
            "tranche": "Tranche de population en 1911",
            "taux": "Morts pour 1 000 habitants",
            "communes": "Communes",
            "morts": "Morts pour la France",
            "habitants": "Habitants en 1911",
        },
        color_discrete_sequence=[GARANCE],
        template=THEME,
    )
    figure.update_traces(
        textposition="outside",
        cliponaxis=False,
        texttemplate="%{y:.1f}",
        hovertemplate=(
            "<b>%{x}</b><br>%{y:.1f} morts pour 1 000 habitants<br>"
            "%{customdata[0]:,} communes · %{customdata[1]:,} morts"
            "<extra></extra>"
        ),
    )
    figure.update_layout(xaxis_title="Tranche de population en 1911")
    return figure
