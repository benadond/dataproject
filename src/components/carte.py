"""Carte des communes colorées selon le taux de morts."""

import pandas as pd
import plotly.express as px
from plotly.graph_objects import Figure


def creer_carte(communes: pd.DataFrame) -> Figure:
    """Place un point par commune, coloré selon son taux de morts."""
    figure = px.scatter_map(
        communes,
        lat="lat",
        lon="lon",
        color="taux",
        hover_name="nom",
        hover_data={"lat": False, "lon": False, "taux": ":.1f"},
        color_continuous_scale="Reds",
        zoom=4.5,
        center={"lat": 46.6, "lon": 2.5},
        map_style="carto-positron",
        labels={"taux": "Morts pour 1 000 hab."},
        title="Morts pour la France pour 1 000 habitants de 1911",
    )
    figure.update_traces(marker={"size": 4})
    figure.update_layout(margin={"l": 0, "r": 0, "t": 40, "b": 0})
    return figure
