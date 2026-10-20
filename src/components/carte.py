"""Carte des communes colorées selon le taux de morts."""

import pandas as pd
import plotly.express as px
from plotly.graph_objects import Figure

CENTRE_FRANCE = {"lat": 46.6, "lon": 2.4}
ZOOM_FRANCE = 5.3
ZOOM_DEPARTEMENT = 7.5


def creer_carte(communes: pd.DataFrame, recentrer: bool = False) -> Figure:
    """Place un point par commune, coloré selon son taux de morts.

    Avec recentrer, la carte se centre sur les communes affichées, par
    exemple celles du département choisi.
    """
    centre, zoom = CENTRE_FRANCE, ZOOM_FRANCE
    if recentrer and not communes.empty:
        centre = {"lat": communes["lat"].mean(), "lon": communes["lon"].mean()}
        zoom = ZOOM_DEPARTEMENT
    figure = px.scatter_map(
        communes,
        lat="lat",
        lon="lon",
        color="taux",
        hover_name="nom",
        hover_data={
            "lat": False,
            "lon": False,
            "departement": True,
            "pop_1911": ":,",
            "morts": ":,",
            "taux": ":.1f",
        },
        color_continuous_scale="Reds",
        # Au-delà de 80, il n'y a presque que des hameaux : sans plafond,
        # l'échelle monte à 175 et toute la France paraît pâle
        range_color=(0, 80),
        zoom=zoom,
        center=centre,
        height=700,
        map_style="carto-positron",
        labels={
            "departement": "Département",
            "pop_1911": "Population en 1911",
            "morts": "Morts pour la France",
            "taux": "Morts pour 1 000 hab.",
        },
        title="Morts pour la France pour 1 000 habitants de 1911",
    )
    # Plotly écrit « Département=34 » : on met « Département : 34 »
    for trace in figure.data:
        trace.hovertemplate = trace.hovertemplate.replace("=", " : ")
    figure.update_traces(marker={"size": 4})
    figure.update_layout(margin={"l": 0, "r": 0, "t": 40, "b": 0})
    return figure
