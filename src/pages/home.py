"""Page d'accueil : filtres, chiffres clés, carte et graphiques."""

import pandas as pd
from dash import Dash, Input, Output, dcc, html
from plotly.graph_objects import Figure

import config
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
from src.components.morts_par_annee import creer_morts_par_annee
from src.utils.common_functions import (
    filtrer_communes,
    filtrer_morts,
    taux_global,
)

ID_RESUME = "resume"
ID_CARTE = "carte"
ID_HISTOGRAMME = "histogramme"
ID_BARRES_TRANCHES = "barres-tranches"
ID_MORTS_PAR_ANNEE = "morts-par-annee"
STYLE_CARTE = {"width": "100%", "height": "700px", "border": "0"}


def resumer(communes: pd.DataFrame) -> str:
    """Donne le nombre de communes, de morts et le taux global."""
    morts = communes["morts"].sum()
    texte = (
        f"{len(communes):,} communes · {morts:,} morts pour la France · "
        f"{taux_global(communes):.1f} morts pour 1 000 habitants"
    )
    return texte.replace(",", " ")


def creer_page(communes: pd.DataFrame) -> html.Div:
    """Crée la page d'accueil, avec les graphiques sur toute la France."""
    departements = communes["departement"].unique().tolist()
    return html.Div(
        [
            creer_filtres(departements),
            html.P(id=ID_RESUME, className="resume"),
            # folium produit une page HTML, affichée dans un cadre
            html.Iframe(id=ID_CARTE, className="carte", style=STYLE_CARTE),
            dcc.Graph(id=ID_HISTOGRAMME),
            dcc.Graph(id=ID_BARRES_TRANCHES),
            dcc.Graph(id=ID_MORTS_PAR_ANNEE),
        ],
        className="page",
    )


def enregistrer_callbacks(
    app: Dash,
    communes: pd.DataFrame,
    soldats: pd.DataFrame,
    contours: dict[str, dict],
) -> None:
    """Met à jour les chiffres clés et les graphiques selon les filtres."""
    toutes_les_tranches = list(config.TRANCHES_POPULATION)

    @app.callback(
        Output(ID_RESUME, "children"),
        Output(ID_CARTE, "srcDoc"),
        Output(ID_HISTOGRAMME, "figure"),
        Output(ID_BARRES_TRANCHES, "figure"),
        Output(ID_MORTS_PAR_ANNEE, "figure"),
        Input(ID_DEPARTEMENTS, "value"),
        Input(ID_TRANCHES, "value"),
        Input(ID_ANNEXEES, "value"),
    )
    def mettre_a_jour(
        departements: list[str] | None,
        tranches: list[str],
        annexees: list[str],
    ) -> tuple[str, str, Figure, Figure, Figure]:
        # Le menu renvoie None tant qu'on n'a rien choisi
        departements = departements or []
        exclure_annexees = VALEUR_EXCLURE in annexees
        selection = filtrer_communes(
            communes, departements, tranches, exclure_annexees
        )
        # Les barres ignorent le filtre de taille : elles servent justement
        # à comparer toutes les tailles entre elles
        toutes_tailles = filtrer_communes(
            communes, departements, toutes_les_tranches, exclure_annexees
        )
        # Le taux de toute la France sert de repère sur l'histogramme
        france = filtrer_communes(
            communes, [], toutes_les_tranches, exclure_annexees
        )
        return (
            resumer(selection),
            creer_carte(selection, contours, recentrer=bool(departements))
            .get_root()
            .render(),
            creer_histogramme(selection, taux_global(france)),
            creer_barres_tranches(toutes_tailles),
            creer_morts_par_annee(filtrer_morts(soldats, selection)),
        )
