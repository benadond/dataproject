"""Page d'accueil : filtres, chiffres clés, carte et graphiques."""

import pandas as pd
from dash import Dash, Input, Output, dcc, html
from plotly.graph_objects import Figure

from src.components.barres_tranches import creer_barres_tranches
from src.components.carte import creer_carte
from src.components.filtres import (
    ID_ANNEXEES,
    ID_DEPARTEMENTS,
    ID_TRANCHES,
    VALEUR_EXCLURE,
    creer_filtres,
)
from src.components.histogramme import creer_histogramme
from src.utils.common_functions import filtrer_communes

ID_RESUME = "resume"
ID_CARTE = "carte"
ID_HISTOGRAMME = "histogramme"
ID_BARRES_TRANCHES = "barres-tranches"


def resumer(communes: pd.DataFrame) -> str:
    """Donne le nombre de communes, de morts et le taux global."""
    population = communes["pop_1911"].sum()
    morts = communes["morts"].sum()
    # Taux global pondéré par la population, et non moyenne des taux :
    # sinon un hameau de 50 habitants pèserait autant que Paris.
    taux = 1000 * morts / population if population else 0
    return (
        f"{len(communes):,} communes · {morts:,} morts pour la France · "
        f"{taux:.1f} morts pour 1 000 habitants".replace(",", " ")
    )


def creer_page(communes: pd.DataFrame) -> html.Div:
    """Crée la page d'accueil, avec les graphiques sur toute la France."""
    departements = communes["departement"].unique().tolist()
    return html.Div(
        [
            creer_filtres(departements),
            html.P(id=ID_RESUME, className="resume"),
            dcc.Graph(id=ID_CARTE, style={"height": "70vh"}),
            dcc.Graph(id=ID_HISTOGRAMME),
            dcc.Graph(id=ID_BARRES_TRANCHES),
        ],
        className="page",
    )


def enregistrer_callbacks(app: Dash, communes: pd.DataFrame) -> None:
    """Met à jour les chiffres clés et les graphiques selon les filtres."""

    @app.callback(
        Output(ID_RESUME, "children"),
        Output(ID_CARTE, "figure"),
        Output(ID_HISTOGRAMME, "figure"),
        Output(ID_BARRES_TRANCHES, "figure"),
        Input(ID_DEPARTEMENTS, "value"),
        Input(ID_TRANCHES, "value"),
        Input(ID_ANNEXEES, "value"),
    )
    def mettre_a_jour(
        departements: list[str] | None,
        tranches: list[str],
        annexees: list[str],
    ) -> tuple[str, Figure, Figure, Figure]:
        # Le menu renvoie None tant qu'on n'a rien choisi
        departements = departements or []
        exclure_annexees = VALEUR_EXCLURE in annexees
        selection = filtrer_communes(
            communes, departements, tranches, exclure_annexees
        )
        # Les barres ignorent le filtre de taille : elles servent justement
        # à comparer toutes les tailles entre elles
        toutes_tailles = filtrer_communes(
            communes, departements, [], exclure_annexees
        )
        return (
            resumer(selection),
            creer_carte(selection),
            creer_histogramme(selection),
            creer_barres_tranches(toutes_tailles),
        )
