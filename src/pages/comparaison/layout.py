"""Page Comparaison : filtres, résumé, carte folium et graphiques."""

from functools import lru_cache
from time import perf_counter
from typing import Any

import pandas as pd
from dash import Dash, dcc, html
from dash.dependencies import Input, Output

import config
from src.components.barres_tranches import creer_barres_tranches
from src.components.carte import creer_carte
from src.components.face_a_face import (
    DEFAUT_TERRITOIRE_A,
    DEFAUT_TERRITOIRE_B,
    ID_CHIFFRES_FACE,
    ID_GRAPH_ANNEES_FACE,
    ID_GRAPH_TRANCHES_FACE,
    ID_OBS_FACE,
    ID_TERRITOIRE_A,
    ID_TERRITOIRE_B,
    calculer_stats_territoire,
    creer_chiffres_face_a_face,
    creer_graph_annees_face,
    creer_graph_tranches_face,
    creer_panneau_face_a_face,
    interpreter_face_a_face,
    nom_territoire,
)
from src.components.filtres import (
    ID_ANNEXEES,
    ID_DEPARTEMENTS,
    ID_DETAIL_CARTE,
    ID_TRANCHES,
    MODE_COMMUNES,
    MODE_DEPARTEMENTS,
    VALEUR_EXCLURE,
    creer_filtres,
)
from src.components.histogramme import creer_histogramme
from src.components.morts_par_annee import creer_morts_par_annee
from src.components.ruralite import creer_ruralite
from src.pages.comparaison.interpretations import (
    TEXTE_BARRES_FIXE,
    TEXTE_CARTE_FIXE,
    TEXTE_HISTOGRAMME_FIXE,
    TEXTE_RURALITE_FIXE,
    creer_observation,
    creer_resume_executif,
    formater_pourcentage,
    formater_taux,
    interpreter_barres_tranches,
    interpreter_carte,
    interpreter_histogramme,
    interpreter_morts_par_annee,
    interpreter_ruralite,
    texte_annees_fixe,
)
from src.utils.common_functions import (
    afficher_etape,
    filtrer_communes,
    filtrer_morts,
    formater_duree,
    lire_contours_departements,
    morts_par_mois,
    separer_milliers,
    taux_global,
)

ID_RESUME = "resume"
ID_CARTE = "carte"
ID_NOTE_CARTE = "note-carte"
ID_HISTOGRAMME = "histogramme"
ID_BARRES_TRANCHES = "barres-tranches"
ID_RURALITE = "ruralite"
ID_MORTS_PAR_ANNEE = "morts-par-annee"
ID_OBS_CARTE = "obs-carte"
ID_OBS_HISTOGRAMME = "obs-histogramme"
ID_OBS_BARRES = "obs-barres"
ID_OBS_RURALITE = "obs-ruralite"
ID_OBS_ANNEES = "obs-annees"
# Sans barre d'outils Plotly : le survol suffit et la page reste sobre
CONFIG_GRAPHIQUE = dcc.Graph.Config(displayModeBar=False, responsive=True)


def resumer(communes: pd.DataFrame) -> list[str | html.Strong]:
    """Résume en une phrase le nombre de communes, de morts et le taux.

    Args:
        communes (pd.DataFrame): Données des communes filtrées.

    Returns:
        list[str | html.Strong]: Liste de fragments de texte et balises strong.
    """
    t_val = taux_global(communes)
    taux = formater_taux(t_val)
    pct = formater_pourcentage(t_val)
    return [
        "Dans les ",
        html.Strong(separer_milliers(len(communes))),
        " communes retenues, ",
        html.Strong(separer_milliers(int(communes["morts"].sum()))),
        " Morts pour la France sont nés, soit ",
        html.Strong(taux, className="taux"),
        f" pour 1 000 habitants de 1911 ({pct}).",
    ]


def creer_panneau(
    titre: str,
    note: str,
    contenu: Any,
    observation: Any = None,
    classe: str = "",
) -> html.Section:
    """Encadre un graphique avec son titre, sa note et son observation.

    Args:
        titre (str): Titre du panneau.
        note (str): Phrase d'explication sous le titre.
        contenu (Any): Composant Dash à afficher.
        observation (Any): Bloc d'observation optionnel.
        classe (str): Classe CSS complémentaire facultative.

    Returns:
        html.Section: Section HTML stylisée pour le graphique.
    """
    enfants: list[Any] = [
        html.H2(titre),
        html.P(note, className="note"),
        contenu,
    ]
    if observation is not None:
        enfants.append(observation)
    return html.Section(enfants, className=f"bloc {classe}".strip())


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


def creer_page(
    communes: pd.DataFrame,
    contours_departements: dict[str, dict[str, Any]] | None = None,
) -> html.Div:
    """Crée la page de comparaison des territoires avec ses graphiques.

    Args:
        communes (pd.DataFrame): Ensemble des communes disponibles.
        contours_departements (dict[str, dict[str, Any]] | None): Contours
            pour les libellés de départements.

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
                        "La carte affiche par défaut les départements pour "
                        "un chargement rapide ; choisissez le mode "
                        "« Communes » pour le niveau communal. Survolez un "
                        "territoire pour ses chiffres. Le bouton ▶, en bas "
                        "à gauche, rejoue la guerre mois par mois.",
                        html.Div(
                            [
                                html.P(
                                    id=ID_NOTE_CARTE,
                                    className="note-chargement",
                                ),
                                dcc.Loading(
                                    # Folium génère un document HTML complet
                                    # qui doit être isolé dans une iframe
                                    html.Iframe(
                                        id=ID_CARTE, className="carte"
                                    ),
                                    color="#a3201d",
                                    type="dot",
                                ),
                            ]
                        ),
                        observation=creer_observation(
                            TEXTE_CARTE_FIXE,
                            ID_OBS_CARTE,
                        ),
                        classe="bloc-carte",
                    ),
                    creer_panneau(
                        "Comment se répartissent les communes",
                        "La ligne pointillée marque le taux de toute la "
                        "France.",
                        creer_graphique(ID_HISTOGRAMME),
                        observation=creer_observation(
                            TEXTE_HISTOGRAMME_FIXE,
                            ID_OBS_HISTOGRAMME,
                        ),
                    ),
                    creer_panneau(
                        "Villages, bourgs et villes",
                        "Ce graphique ignore le filtre de taille pour "
                        "comparer toutes les tailles entre elles.",
                        creer_graphique(ID_BARRES_TRANCHES),
                        observation=creer_observation(
                            TEXTE_BARRES_FIXE,
                            ID_OBS_BARRES,
                        ),
                    ),
                    creer_panneau(
                        "Ruralité et tribut, département par département",
                        "Chaque point représente un département selon sa part "
                        "de population rurale et son taux de mortalité.",
                        creer_graphique(ID_RURALITE),
                        observation=creer_observation(
                            TEXTE_RURALITE_FIXE,
                            ID_OBS_RURALITE,
                        ),
                    ),
                    creer_panneau(
                        "Année après année",
                        "Les soldats nés dans les communes retenues, selon "
                        "l'année de leur mort.",
                        creer_graphique(ID_MORTS_PAR_ANNEE),
                        observation=creer_observation(
                            texte_annees_fixe(),
                            ID_OBS_ANNEES,
                        ),
                    ),
                    creer_panneau_face_a_face(
                        departements, contours_departements
                    ),
                    creer_resume_executif(),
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
    contours_departements: dict[str, dict[str, Any]] | None = None,
) -> None:
    """Enregistre le callback de mise à jour des graphiques et du résumé.

    Args:
        app (Dash): Application Dash sur laquelle brancher le callback.
        communes (pd.DataFrame): Table des communes de référence.
        soldats (pd.DataFrame): Table des soldats nettoyée.
        contours (dict[str, dict[str, Any]]): Contours GeoJSON par code INSEE.
        contours_departements (dict[str, dict[str, Any]] | None): Contours
            des départements.

    Returns:
        None: Aucune valeur renvoyée.
    """
    if contours_departements is None:
        if config.CONTOURS_DEPARTEMENTS_FILE.exists():
            contours_departements = lire_contours_departements()
        else:
            contours_departements = {}

    toutes_les_tranches = list(config.TRANCHES_POPULATION)

    @lru_cache(maxsize=config.CACHE_MAXSIZE_CARTES)
    def generer_carte_html(
        mode_detail: str,
        deps_tuple: tuple[str, ...],
        tranches_tuple: tuple[str, ...],
        exclure: bool,
    ) -> str:
        """Génère le rendu HTML de la carte folium avec mise en cache.

        Args:
            mode_detail (str): « departements » ou « communes ».
            deps_tuple (tuple[str, ...]): Départements sélectionnés triés.
            tranches_tuple (tuple[str, ...]): Tranches de population triées.
            exclure (bool): Vrai pour exclure l'Alsace-Moselle.

        Returns:
            str: Code HTML complet de la carte folium.
        """
        deps = list(deps_tuple)
        trchs = list(tranches_tuple)
        sel = filtrer_communes(communes, deps, trchs, exclure)
        mrts = filtrer_morts(soldats, sel)
        return (
            creer_carte(
                sel,
                contours,
                recentrer=bool(deps),
                morts_du_mois=morts_par_mois(mrts, sel),
                mode_detail=mode_detail,
                contours_departements=contours_departements,
            )
            .get_root()
            .render()
        )

    # Pré-chauffe le cache au démarrage sur les deux vues par défaut
    afficher_etape("Préparation des cartes (pré-calcul)")
    debut_cartes = perf_counter()
    tranches_defaut = tuple(sorted(toutes_les_tranches))
    generer_carte_html(MODE_DEPARTEMENTS, (), tranches_defaut, True)
    generer_carte_html(MODE_COMMUNES, (), tranches_defaut, True)
    duree_cartes = perf_counter() - debut_cartes
    afficher_etape(
        f"Préparation des cartes terminée en {formater_duree(duree_cartes)} s"
    )

    @app.callback(
        [
            Output(component_id=ID_RESUME, component_property="children"),
            Output(component_id=ID_CARTE, component_property="srcDoc"),
            Output(component_id=ID_HISTOGRAMME, component_property="figure"),
            Output(
                component_id=ID_BARRES_TRANCHES,
                component_property="figure",
            ),
            Output(component_id=ID_RURALITE, component_property="figure"),
            Output(
                component_id=ID_MORTS_PAR_ANNEE,
                component_property="figure",
            ),
            Output(component_id=ID_OBS_CARTE, component_property="children"),
            Output(
                component_id=ID_OBS_HISTOGRAMME,
                component_property="children",
            ),
            Output(component_id=ID_OBS_BARRES, component_property="children"),
            Output(
                component_id=ID_OBS_RURALITE,
                component_property="children",
            ),
            Output(component_id=ID_OBS_ANNEES, component_property="children"),
            Output(component_id=ID_NOTE_CARTE, component_property="children"),
        ],
        [
            Input(component_id=ID_DEPARTEMENTS, component_property="value"),
            Input(component_id=ID_TRANCHES, component_property="value"),
            Input(component_id=ID_ANNEXEES, component_property="value"),
            Input(component_id=ID_DETAIL_CARTE, component_property="value"),
        ],
    )
    def mettre_a_jour(
        departements: list[str] | None,
        tranches: list[str],
        annexees: list[str],
        mode_detail: str | None = MODE_DEPARTEMENTS,
    ) -> list[Any]:
        """Met à jour le résumé et les graphiques selon les filtres.

        Args:
            departements (list[str] | None): Liste des départements choisis.
            tranches (list[str]): Liste des tranches de taille sélectionnées.
            annexees (list[str]): Options d'exclusion des annexées.
            mode_detail (str | None): Niveau de détail (départements/communes).

        Returns:
            list[Any]: Nouveaux contenus pour le résumé et les graphiques.
        """
        # Le composant dcc.Dropdown renvoie None tant qu'aucun choix n'est fait
        departements = departements or []
        mode = mode_detail or MODE_DEPARTEMENTS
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
        taux_nat = taux_global(france)
        carte_html = generer_carte_html(
            mode,
            tuple(sorted(departements)),
            tuple(sorted(tranches)),
            exclure_annexees,
        )
        note_carte = ""
        if mode == MODE_COMMUNES and not departements:
            note_carte = (
                "Affichage de 33 000 communes : le chargement peut "
                "prendre quelques secondes."
            )
        return [
            resumer(selection),
            carte_html,
            creer_histogramme(selection, taux_nat),
            creer_barres_tranches(toutes_tailles),
            creer_ruralite(toutes_tailles),
            creer_morts_par_annee(morts),
            interpreter_carte(selection, taux_nat, departements, france),
            interpreter_histogramme(selection, taux_nat),
            interpreter_barres_tranches(toutes_tailles),
            interpreter_ruralite(toutes_tailles),
            interpreter_morts_par_annee(morts),
            note_carte,
        ]

    @app.callback(
        [
            Output(
                component_id=ID_CHIFFRES_FACE,
                component_property="children",
            ),
            Output(
                component_id=ID_GRAPH_ANNEES_FACE,
                component_property="figure",
            ),
            Output(
                component_id=ID_GRAPH_TRANCHES_FACE,
                component_property="figure",
            ),
            Output(
                component_id=ID_OBS_FACE,
                component_property="children",
            ),
        ],
        [
            Input(component_id=ID_TERRITOIRE_A, component_property="value"),
            Input(component_id=ID_TERRITOIRE_B, component_property="value"),
        ],
    )
    def mettre_a_jour_face_a_face(
        territoire_a: str | None,
        territoire_b: str | None,
    ) -> list[Any]:
        """Met à jour les chiffres clés et graphiques du face-à-face.

        Args:
            territoire_a (str | None): Territoire choisi pour A.
            territoire_b (str | None): Territoire choisi pour B.

        Returns:
            list[Any]: Chiffres clés, 2 graphiques et texte comparatif.
        """
        code_a = territoire_a or DEFAUT_TERRITOIRE_A
        code_b = territoire_b or DEFAUT_TERRITOIRE_B
        ref_france = communes[~communes["annexee_1914"]]
        stats_a = calculer_stats_territoire(
            communes, soldats, code_a, ref_france
        )
        stats_b = calculer_stats_territoire(
            communes, soldats, code_b, ref_france
        )
        nom_a = nom_territoire(code_a, contours_departements)
        nom_b = nom_territoire(code_b, contours_departements)
        return [
            creer_chiffres_face_a_face(stats_a, stats_b, nom_a, nom_b),
            creer_graph_annees_face(stats_a, stats_b, nom_a, nom_b),
            creer_graph_tranches_face(stats_a, stats_b, nom_a, nom_b),
            interpreter_face_a_face(stats_a, stats_b, nom_a, nom_b),
        ]
