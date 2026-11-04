"""Page d'accueil : filtres, chiffres clés, carte et graphiques."""

import pandas as pd
from dash import Dash, Input, Output, dcc, html
from dash.development.base_component import Component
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
    morts_par_mois,
    taux_global,
)

ID_RESUME = "resume"
ID_CARTE = "carte"
ID_HISTOGRAMME = "histogramme"
ID_BARRES_TRANCHES = "barres-tranches"
ID_MORTS_PAR_ANNEE = "morts-par-annee"
# Sans barre d'outils Plotly : le survol suffit et la page reste sobre
CONFIG_GRAPHIQUE = dcc.Graph.Config(displayModeBar=False, responsive=True)


def separer_milliers(nombre: int) -> str:
    """Écrit 71370 sous la forme « 71 370 »."""
    return f"{nombre:,}".replace(",", "\u202f")


def resumer(communes: pd.DataFrame) -> list:
    """Donne, en une phrase, le nombre de communes, de morts et le taux
    global, les chiffres mis en valeur."""
    taux = f"{taux_global(communes):.1f}".replace(".", ",")
    return [
        "Dans les ",
        html.Strong(separer_milliers(len(communes))),
        " communes retenues, ",
        html.Strong(separer_milliers(int(communes["morts"].sum()))),
        " Morts pour la France sont nés, soit ",
        html.Strong(taux, className="taux"),
        " pour 1 000 habitants de 1911.",
    ]


def creer_panneau(
    titre: str, note: str, contenu: Component, classe: str = ""
) -> html.Section:
    """Encadre un graphique avec son titre et une phrase pour le lire."""
    return html.Section(
        [html.H2(titre), html.P(note, className="note"), contenu],
        className=f"bloc {classe}".strip(),
    )


def creer_graphique(identifiant: str) -> html.Div:
    """Crée un graphique Plotly sans barre d'outils, dans un cadre qui
    fixe sa hauteur.

    Dash 4 impose au graphique une hauteur de 100 % de son parent et ne
    lui transmet pas sa classe : sans ce cadre, sa hauteur vaut zéro et
    il déborde sur les graphiques suivants.
    """
    return html.Div(
        dcc.Graph(
            id=identifiant, config=CONFIG_GRAPHIQUE, style={"height": "100%"}
        ),
        className="graphique",
    )


def creer_page(communes: pd.DataFrame) -> html.Div:
    """Crée la page d'accueil, avec les graphiques sur toute la France."""
    departements = communes["departement"].unique().tolist()
    return html.Div(
        [
            creer_filtres(departements),
            html.Main(
                [
                    html.P(id=ID_RESUME, className="resume"),
                    creer_panneau(
                        "Le tribut de chaque département",
                        "Vue de loin, chaque commune prend la couleur du taux "
                        "de son département ; zoomez pour voir celle de son "
                        "propre taux. Survolez une commune pour ses chiffres. "
                        "Le bouton ▶, en bas à gauche, rejoue la guerre mois "
                        "par mois, d'août 1914 à décembre 1919.",
                        dcc.Loading(
                            # folium produit une page HTML, affichée dans
                            # un cadre
                            html.Iframe(id=ID_CARTE, className="carte"),
                            color="#a3201d",
                            type="dot",
                        ),
                        "bloc-carte",
                    ),
                    creer_panneau(
                        "Comment se répartissent les communes",
                        "La ligne pointillée marque le taux de toute la "
                        "France.",
                        creer_graphique(ID_HISTOGRAMME),
                    ),
                    creer_panneau(
                        "Villages, bourgs et villes",
                        "Ce graphique ignore le filtre de taille pour comparer "
                        "toutes les tailles entre elles.",
                        creer_graphique(ID_BARRES_TRANCHES),
                    ),
                    creer_panneau(
                        "Année après année",
                        "Les soldats nés dans les communes retenues, selon "
                        "l'année de leur mort.",
                        creer_graphique(ID_MORTS_PAR_ANNEE),
                    ),
                ],
                className="contenu",
            ),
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
    ) -> tuple[list, str, Figure, Figure, Figure]:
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
        morts = filtrer_morts(soldats, selection)
        # Le taux de toute la France sert de repère sur l'histogramme
        france = filtrer_communes(
            communes, [], toutes_les_tranches, exclure_annexees
        )
        return (
            resumer(selection),
            creer_carte(
                selection,
                contours,
                recentrer=bool(departements),
                morts_du_mois=morts_par_mois(morts, selection),
            )
            .get_root()
            .render(),
            creer_histogramme(selection, taux_global(france)),
            creer_barres_tranches(toutes_tailles),
            creer_morts_par_annee(morts),
        )
