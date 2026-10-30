"""Couleurs et thème Plotly communs à tous les graphiques du dashboard.

Les couleurs reprennent celles de l'armée française de la Grande Guerre :
le rouge garance des pantalons de 1914 pour les données, le bleu horizon
des uniformes de 1915 pour le reste.
"""

import plotly.graph_objects as go

ENCRE = "#1c2431"
GRIS = "#5d6673"
FILET = "#d5d7d2"
BLEU_HORIZON = "#6e8aa5"
GARANCE = "#a3201d"
POLICE = "Libre Franklin, Helvetica Neue, Arial, sans-serif"

THEME = go.layout.Template(
    layout={
        "font": {"family": POLICE, "color": ENCRE, "size": 13},
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "colorway": [GARANCE, BLEU_HORIZON],
        "margin": {"t": 28, "r": 16, "b": 48, "l": 56},
        "hoverlabel": {
            "bgcolor": ENCRE,
            "bordercolor": ENCRE,
            "font": {"family": POLICE, "color": "#ffffff", "size": 13},
        },
        "xaxis": {
            "showgrid": False,
            "linecolor": FILET,
            "ticks": "",
            "tickfont": {"color": GRIS},
            "title": {"font": {"color": GRIS, "size": 12}},
        },
        "yaxis": {
            "gridcolor": FILET,
            "zeroline": False,
            "tickfont": {"color": GRIS},
            "title": {"font": {"color": GRIS, "size": 12}},
        },
        "separators": ", ",
    },
    data={"bar": [go.Bar(marker={"line": {"width": 0}})]},
)
