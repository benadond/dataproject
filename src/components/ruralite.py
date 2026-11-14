"""Nuage de points : corrélation entre ruralité et tribut par département."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.graph_objects import Figure

from src.components.theme import BLEU_HORIZON, ENCRE, GARANCE, THEME
from src.utils.common_functions import ruralite_par_departement


def creer_ruralite(communes: pd.DataFrame) -> Figure:
    """Affiche la part de population rurale et le taux de chaque département.

    Args:
        communes (pd.DataFrame): Communes sélectionnées pour l'analyse.

    Returns:
        Figure: Nuage de points Plotly avec droite de tendance discrète.
    """
    donnees = ruralite_par_departement(communes)
    if donnees.empty:
        figure = px.scatter(
            donnees,
            x="part_rurale",
            y="taux",
            template=THEME,
            labels={
                "part_rurale": "Part en communes < 2 000 hab. (%)",
                "taux": "Morts pour 1 000 habitants",
            },
        )
        figure.update_layout(
            xaxis={"range": [0, 100]},
            yaxis={"range": [0, 60]},
        )
        return figure

    figure = px.scatter(
        donnees,
        x="part_rurale",
        y="taux",
        hover_name="departement",
        hover_data=["pop_totale", "morts"],
        labels={
            "part_rurale": "Part en communes < 2 000 hab. (%)",
            "taux": "Morts pour 1 000 habitants",
            "departement": "Département",
            "pop_totale": "Population 1911",
            "morts": "Morts pour la France",
        },
        color_discrete_sequence=[GARANCE],
        template=THEME,
    )
    figure.update_traces(
        marker={"size": 8, "opacity": 0.85},
        hovertemplate=(
            "<b>Département %{hovertext}</b><br>"
            "Part rurale : %{x:.1f} %<br>"
            "Taux : %{y:.1f} pour 1 000 hab.<br>"
            "Population 1911 : %{customdata[0]:,}<br>"
            "Morts : %{customdata[1]:,}"
            "<extra></extra>"
        ),
    )

    if len(donnees) >= 2:
        x_min = float(donnees["part_rurale"].min())
        x_max = float(donnees["part_rurale"].max())
        var_x = float(donnees["part_rurale"].var())
        if x_min != x_max and var_x > 0:
            cov_xy = float(donnees["part_rurale"].cov(donnees["taux"]))
            pente = cov_xy / var_x
            intercept = float(donnees["taux"].mean()) - pente * float(
                donnees["part_rurale"].mean()
            )
            figure.add_trace(
                go.Scatter(
                    x=[x_min, x_max],
                    y=[pente * x_min + intercept, pente * x_max + intercept],
                    mode="lines",
                    line={"dash": "dot", "color": BLEU_HORIZON, "width": 2},
                    name="Tendance",
                    hoverinfo="skip",
                    showlegend=False,
                )
            )

    if len(donnees) >= 3:
        dx = donnees["part_rurale"] - donnees["part_rurale"].mean()
        dy = donnees["taux"] - donnees["taux"].mean()
        denom = ((dx**2).sum() * (dy**2).sum()) ** 0.5
        corr = float((dx * dy).sum() / denom) if denom > 0 else 0.0
        texte_corr = f"Corrélation : r = {corr:+.2f}".replace(".", ",")
        figure.add_annotation(
            text=texte_corr,
            xref="paper",
            yref="paper",
            x=0.03,
            y=0.95,
            showarrow=False,
            font={"color": ENCRE, "size": 12},
        )

    figure.update_layout(xaxis={"range": [0, 100]})
    return figure
