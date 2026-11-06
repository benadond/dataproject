"""Page Comparaison : filtres, résumé, carte folium et graphiques."""

from typing import Any

import pandas as pd
from dash import Dash, dcc, html
from dash.dependencies import Input, Output
from dash.development.base_component import Component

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
    """Formate un entier avec des espaces fines entre les milliers.

    Args:
        nombre (int): Nombre à formater.

    Returns:
        str: Chaîne formatée avec séparateur de milliers.
    """
    return f"{nombre:,}".replace(",", " ")


def resumer(communes: pd.DataFrame) -> list[str | html.Strong]:
    """Résume en une phrase le nombre de communes, de morts et le taux.

    Args:
        communes (pd.DataFrame): Données des communes filtrées.

    Returns:
        list[str | html.Strong]: Liste de fragments de texte et balises strong.
    """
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
    titre: str,
    note: str,
    contenu: Component,
    classe: str = "",
) -> html.Section:
    """Encadre un graphique avec son titre et sa note explicative.

    Args:
        titre (str): Titre du panneau.
        note (str): Phrase d'explication sous le titre.
        contenu (Component): Composant Dash à afficher.
        classe (str): Classe CSS complémentaire facultative.

    Returns:
        html.Section: Section HTML stylisée pour le graphique.
    """
    return html.Section(
        [html.H2(titre), html.P(note, className="note"), contenu],
        className=f"bloc {classe}".strip(),
    )


def creer_graphique(identifiant: str) -> html.Div:
    """Crée un composant Graphique dans un cadre à hauteur fixée.

    Args:
        identifiant (str): Identifiant Dash du composant dcc.Graph.

    Returns:
        html.Div: Cadre contenant le graphique Plotly.
    """
    # Dash 4 impose au graphique 100 % de la hauteur de son parent sans lui
    # transmettre sa classe : le cadre externe fixe la hauteur effective
    return html.Div(
        dcc.Graph(
            id=identifiant,
            config=CONFIG_GRAPHIQUE,
            style={"height": "100%"},
        ),
        className="graphique",
    )


def creer_page(communes: pd.DataFrame) -> html.Div:
    """Crée la page de comparaison des territoires avec ses graphiques.

    Args:
        communes (pd.DataFrame): Ensemble des communes disponibles.

    Returns:
        html.Div: Contenu complet de la page de comparaison.
    """
    departements = communes["departement"].unique().tolist()
    return html.Div(
        [
            html.Header(
                html.H1("Comparaison"),
                className="header",
            ),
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
                            # Folium génère un document HTML complet qui doit
                            # être isolé dans une iframe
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
                        "Ce graphique ignore le filtre de taille pour "
                        "comparer toutes les tailles entre elles.",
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
    contours: dict[str, dict[str, Any]],
) -> None:
    """Enregistre le callback de mise à jour des graphiques et du résumé.

    Args:
        app (Dash): Application Dash sur laquelle brancher le callback.
        communes (pd.DataFrame): Table des communes de référence.
        soldats (pd.DataFrame): Table des soldats nettoyée.
        contours (dict[str, dict[str, Any]]): Contours GeoJSON par code INSEE.

    Returns:
        None: Aucune valeur renvoyée.
    """
    toutes_les_tranches = list(config.TRANCHES_POPULATION)

    @app.callback(
        [
            Output(component_id=ID_RESUME, component_property="children"),
            Output(component_id=ID_CARTE, component_property="srcDoc"),
            Output(component_id=ID_HISTOGRAMME, component_property="figure"),
            Output(
                component_id=ID_BARRES_TRANCHES,
                component_property="figure",
            ),
            Output(
                component_id=ID_MORTS_PAR_ANNEE,
                component_property="figure",
            ),
        ],
        [
            Input(component_id=ID_DEPARTEMENTS, component_property="value"),
            Input(component_id=ID_TRANCHES, component_property="value"),
            Input(component_id=ID_ANNEXEES, component_property="value"),
        ],
    )
    def mettre_a_jour(
        departements: list[str] | None,
        tranches: list[str],
        annexees: list[str],
    ) -> list[Any]:
        """Met à jour le résumé et les quatre graphiques selon les filtres.

        Args:
            departements (list[str] | None): Liste des départements choisis.
            tranches (list[str]): Liste des tranches de taille sélectionnées.
            annexees (list[str]): Options d'exclusion des annexées.

        Returns:
            list[Any]: Nouveaux contenus pour le résumé et les graphiques.
        """
        # Le composant dcc.Dropdown renvoie None tant qu'aucun choix n'est fait
        departements = departements or []
        exclure_annexees = VALEUR_EXCLURE in annexees
        selection = filtrer_communes(
            communes, departements, tranches, exclure_annexees
        )
        # Les barres par taille comparent toutes les catégories : on ignore
        # volontairement le filtre de taille sur ce graphique
        toutes_tailles = filtrer_communes(
            communes, departements, toutes_les_tranches, exclure_annexees
        )
        morts = filtrer_morts(soldats, selection)
        # Le taux national sert de référence constante sur l'histogramme
        france = filtrer_communes(
            communes, [], toutes_les_tranches, exclure_annexees
        )
        carte_html = (
            creer_carte(
                selection,
                contours,
                recentrer=bool(departements),
                morts_du_mois=morts_par_mois(morts, selection),
            )
            .get_root()
            .render()
        )
        return [
            resumer(selection),
            carte_html,
            creer_histogramme(selection, taux_global(france)),
            creer_barres_tranches(toutes_tailles),
            creer_morts_par_annee(morts),
        ]
