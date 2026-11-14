"""Composant de comparaison directe face à face entre deux territoires."""

from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import dcc, html

import config
from src.components.filtres import libelle_departement
from src.components.theme import BLEU_HORIZON, ENCRE, GARANCE, THEME
from src.pages.comparaison.interpretations import (
    chiffre,
    creer_observation,
    formater_pourcentage,
    formater_taux,
)
from src.utils.common_functions import separer_milliers, taux_par_tranche

ID_PANNEAU_FACE = "panneau-face-a-face"
ID_TERRITOIRE_A = "filtre-face-a"
ID_TERRITOIRE_B = "filtre-face-b"
ID_CHIFFRES_FACE = "face-chiffres"
ID_GRAPH_ANNEES_FACE = "face-graph-annees"
ID_GRAPH_TRANCHES_FACE = "face-graph-tranches"
ID_OBS_FACE = "face-obs"

VALEUR_FRANCE = "FRANCE"
DEFAUT_TERRITOIRE_A = "48"
DEFAUT_TERRITOIRE_B = "75"
CONFIG_GRAPHIQUE = dcc.Graph.Config(displayModeBar=False, responsive=True)


def nom_territoire(
    code: str,
    contours_departements: dict[str, dict[str, Any]] | None = None,
) -> str:
    """Donne le nom complet du territoire (ex. « 48 — Lozère »).

    Args:
        code (str): Code département ou « FRANCE ».
        contours_departements (dict[str, dict[str, Any]] | None): Contours.

    Returns:
        str: Libellé complet du territoire.
    """
    if code == VALEUR_FRANCE:
        return "France entière"
    lib = libelle_departement(code)
    nom = (
        contours_departements.get(code, {}).get("nom", "")
        if contours_departements
        else ""
    )
    return f"{lib} — {nom}" if nom else lib


def options_territoires(
    departements: list[str],
    contours_departements: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, str]]:
    """Construit la liste des options pour les sélecteurs de territoire.

    Args:
        departements (list[str]): Liste des codes disponibles.
        contours_departements (dict[str, dict[str, Any]] | None): Contours.

    Returns:
        list[dict[str, str]]: Options Dash pour dcc.Dropdown.
    """
    codes = sorted(departements, key=libelle_departement)
    return [
        {"label": "France entière", "value": VALEUR_FRANCE},
        *[
            {
                "label": nom_territoire(code, contours_departements),
                "value": code,
            }
            for code in codes
        ],
    ]


def _calculer_rang_departement(code: str, reference: pd.DataFrame) -> str:
    """Calcule le rang d'un département à partir de la table triée.

    Args:
        code (str): Code département.
        reference (pd.DataFrame): Communes de référence (hors annexées).

    Returns:
        str: Rang sous la forme « 1er sur 93 » ou « 14e sur 93 ».
    """
    if code == VALEUR_FRANCE:
        return "Référence"
    tot = reference.groupby("departement")[["morts", "pop_1911"]].sum()
    tot["taux"] = 1000.0 * tot["morts"] / tot["pop_1911"]
    if code not in tot.index:
        return "Hors classement"
    taux_code = float(pd.to_numeric(tot.loc[code, "taux"]))
    rang = int((tot["taux"] > taux_code).sum()) + 1
    suffixe = "er" if rang == 1 else "e"
    return f"{rang}{suffixe} sur {len(tot)}"


def _stats_soldats(s: pd.DataFrame, morts: int, pop: int) -> dict[str, Any]:
    """Calcule l'âge médian et les profils annuels des soldats.

    Args:
        s (pd.DataFrame): Données individuelles des soldats du territoire.
        morts (int): Nombre total de morts.
        pop (int): Population 1911 du territoire.

    Returns:
        dict[str, Any]: Dictionnaire avec âge médian et profils annuels.
    """
    ages = s["age"].dropna()
    comptes = (
        s["annee_deces"]
        .value_counts()
        .reindex(range(config.ANNEE_DEBUT, config.ANNEE_FIN + 1), fill_value=0)
    )
    return {
        "age_median": float(ages.median()) if not ages.empty else None,
        "annee_max": int(str(comptes.idxmax())) if comptes.max() > 0 else None,
        "part_1914": (
            100.0 * int(comptes.get(1914, 0)) / morts if morts > 0 else 0.0
        ),
        "taux_par_annee": {
            int(str(annee)): (1000.0 * count / pop if pop > 0 else 0.0)
            for annee, count in comptes.items()
        },
    }


def calculer_stats_territoire(
    communes: pd.DataFrame,
    soldats: pd.DataFrame,
    code: str,
    reference: pd.DataFrame,
) -> dict[str, Any]:
    """Calcule l'ensemble des indicateurs pour un territoire donné.

    Args:
        communes (pd.DataFrame): Table des communes.
        soldats (pd.DataFrame): Table des soldats.
        code (str): Code département ou « FRANCE ».
        reference (pd.DataFrame): Table de référence non annexée.

    Returns:
        dict[str, Any]: Dictionnaire complet des statistiques du territoire.
    """
    if code == VALEUR_FRANCE:
        c = reference
    else:
        c = communes[communes["departement"] == code]

    s = soldats[soldats["code_insee"].isin(c["code_insee"])]
    pop = int(c["pop_1911"].sum())
    morts = int(c["morts"].sum())
    taux = 1000.0 * morts / pop if pop > 0 else 0.0

    pop_rur = c[c["pop_1911"] < 2000]["pop_1911"].sum()
    part_rur = 100.0 * pop_rur / pop if pop > 0 else 0.0

    stats = {
        "code": code,
        "pop_1911": pop,
        "morts": morts,
        "taux": taux,
        "rang": _calculer_rang_departement(code, reference),
        "part_rurale": part_rur,
        "taux_par_tranche": taux_par_tranche(c),
    }
    stats.update(_stats_soldats(s, morts, pop))
    return stats


def _creer_colonne_chiffres(
    stats: dict[str, Any], nom: str, classe_couleur: str
) -> html.Div:
    """Crée la colonne de chiffres clés pour un territoire donné.

    Args:
        stats (dict[str, Any]): Statistiques calculées du territoire.
        nom (str): Nom d'affichage du territoire.
        classe_couleur (str): Classe CSS (territoire-a ou territoire-b).

    Returns:
        html.Div: Bloc HTML de la colonne avec ses chiffres clés.
    """
    age_str = (
        f"{stats['age_median']:.1f} ans".replace(".", ",")
        if stats["age_median"] is not None
        else "—"
    )
    taux_str = formater_taux(stats["taux"])
    pct_str = formater_pourcentage(stats["taux"])
    part_rur_str = ",".join(f"{stats['part_rurale']:.1f}".split(".")) + " %"
    pop_str = separer_milliers(stats["pop_1911"])
    morts_str = separer_milliers(stats["morts"])

    metriques = [
        (f"Taux pour 1 000 hab. ({pct_str})", taux_str, True),
        ("Rang national", stats["rang"], False),
        ("Morts pour la France", morts_str, False),
        ("Population en 1911", pop_str, False),
        ("Part rurale (< 2 000 hab.)", part_rur_str, False),
        ("Âge médian au décès", age_str, False),
    ]
    cartes = [
        html.Div(
            [
                html.Div(
                    valeur,
                    className="valeur taux" if est_taux else "valeur",
                ),
                html.Div(libelle, className="libelle"),
            ],
            className="chiffre-cle",
        )
        for libelle, valeur, est_taux in metriques
    ]
    return html.Div(
        [
            html.H3(nom, className="titre-territoire"),
            html.Div(cartes, className="chiffres-territoire"),
        ],
        className=f"colonne-face {classe_couleur}",
    )


def creer_chiffres_face_a_face(
    stats_a: dict[str, Any],
    stats_b: dict[str, Any],
    nom_a: str,
    nom_b: str,
) -> html.Div:
    """Affiche les deux colonnes de chiffres clés côte à côte.

    Args:
        stats_a (dict[str, Any]): Statistiques du territoire A.
        stats_b (dict[str, Any]): Statistiques du territoire B.
        nom_a (str): Libellé du territoire A.
        nom_b (str): Libellé du territoire B.

    Returns:
        html.Div: Conteneur de la grille comparative des chiffres clés.
    """
    return html.Div(
        [
            _creer_colonne_chiffres(stats_a, nom_a, "territoire-a"),
            _creer_colonne_chiffres(stats_b, nom_b, "territoire-b"),
        ],
        className="grille-face-a-face",
    )


def creer_graph_annees_face(
    stats_a: dict[str, Any],
    stats_b: dict[str, Any],
    nom_a: str,
    nom_b: str,
) -> go.Figure:
    """Crée le graphique facetté des taux annuels de mortalité.

    Args:
        stats_a (dict[str, Any]): Statistiques du territoire A.
        stats_b (dict[str, Any]): Statistiques du territoire B.
        nom_a (str): Libellé du territoire A.
        nom_b (str): Libellé du territoire B.

    Returns:
        go.Figure: Graphique Plotly Express facetté.
    """
    annees = [str(a) for a in range(config.ANNEE_DEBUT, config.ANNEE_FIN + 1)]
    lignes: list[dict[str, Any]] = []
    for annee_int in range(config.ANNEE_DEBUT, config.ANNEE_FIN + 1):
        lignes.append(
            {
                "annee": str(annee_int),
                "taux": stats_a["taux_par_annee"].get(annee_int, 0.0),
                "territoire": nom_a,
            }
        )
    if nom_a != nom_b:
        for annee_int in range(config.ANNEE_DEBUT, config.ANNEE_FIN + 1):
            lignes.append(
                {
                    "annee": str(annee_int),
                    "taux": stats_b["taux_par_annee"].get(annee_int, 0.0),
                    "territoire": nom_b,
                }
            )
    df = pd.DataFrame(lignes)
    categories = [nom_a] if nom_a == nom_b else [nom_a, nom_b]
    couleurs = {nom_a: GARANCE, nom_b: BLEU_HORIZON}
    fig = px.bar(
        df,
        x="annee",
        y="taux",
        facet_col="territoire",
        color="territoire",
        color_discrete_map=couleurs,
        category_orders={"territoire": categories, "annee": annees},
        labels={
            "annee": "Année de décès",
            "taux": "Taux pour 1 000 hab.",
            "territoire": "Département",
        },
    )
    fig.update_layout(
        template=THEME,
        showlegend=False,
        title={
            "text": "Morts pour 1 000 hab. par année de décès",
            "font": {"size": 14, "color": ENCRE},
            "x": 0.0,
            "xanchor": "left",
        },
        margin={"t": 36, "r": 16, "b": 40, "l": 48},
    )
    fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
    fig.update_yaxes(title_text="Taux pour 1 000 hab.", col=1)
    fig.update_xaxes(title_text="Année de décès")
    fig.update_traces(
        hovertemplate="%{x} : <b>%{y:.1f}</b> pour 1 000 hab.<extra></extra>"
    )
    return fig


def creer_graph_tranches_face(
    stats_a: dict[str, Any],
    stats_b: dict[str, Any],
    nom_a: str,
    nom_b: str,
) -> go.Figure:
    """Crée le graphique facetté des taux par tranche de taille.

    Args:
        stats_a (dict[str, Any]): Statistiques du territoire A.
        stats_b (dict[str, Any]): Statistiques du territoire B.
        nom_a (str): Libellé du territoire A.
        nom_b (str): Libellé du territoire B.

    Returns:
        go.Figure: Graphique Plotly Express facetté.
    """
    tranches_ordre = list(config.TRANCHES_POPULATION)
    df_a = stats_a["taux_par_tranche"].copy()
    df_a["territoire"] = nom_a
    if nom_a != nom_b:
        df_b = stats_b["taux_par_tranche"].copy()
        df_b["territoire"] = nom_b
        df = pd.concat([df_a, df_b], ignore_index=True)
    else:
        df = df_a

    categories = [nom_a] if nom_a == nom_b else [nom_a, nom_b]
    couleurs = {nom_a: GARANCE, nom_b: BLEU_HORIZON}
    fig = px.bar(
        df,
        x="tranche",
        y="taux",
        facet_col="territoire",
        color="territoire",
        color_discrete_map=couleurs,
        category_orders={
            "territoire": categories,
            "tranche": tranches_ordre,
        },
        labels={
            "tranche": "Tranche de population en 1911",
            "taux": "Taux pour 1 000 hab.",
            "territoire": "Département",
        },
    )
    fig.update_layout(
        template=THEME,
        showlegend=False,
        title={
            "text": "Taux selon la taille de commune",
            "font": {"size": 14, "color": ENCRE},
            "x": 0.0,
            "xanchor": "left",
        },
        margin={"t": 36, "r": 16, "b": 40, "l": 48},
    )
    fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
    fig.update_yaxes(title_text="Taux pour 1 000 hab.", col=1)
    fig.update_xaxes(title_text="Tranche de population en 1911")
    fig.update_traces(
        hovertemplate="%{x} : <b>%{y:.1f}</b> pour 1 000 hab.<extra></extra>"
    )
    return fig


def _alerte_alsace(
    code_a: str, code_b: str, nom_a: str, nom_b: str
) -> html.P | None:
    """Signale avec prudence la présence d'un département annexé.

    Args:
        code_a (str): Code du territoire A.
        code_b (str): Code du territoire B.
        nom_a (str): Nom du territoire A.
        nom_b (str): Nom du territoire B.

    Returns:
        html.P | None: Paragraphe d'avertissement ou None si non concerné.
    """
    annexes = {"67", "68", "57"}
    concernes: list[str] = []
    if code_a in annexes:
        concernes.append(nom_a)
    if code_b in annexes:
        concernes.append(nom_b)
    if not concernes:
        return None
    noms = " et ".join(concernes)
    return html.P(
        f"Attention : {noms} faisait partie de l'Alsace-Moselle en 1914. "
        "Ses soldats ont majoritairement servi dans l'armée allemande et "
        "sont presque absents de la base Mémoire des hommes, ce qui explique "
        "un taux apparent très faible."
    )


def _comparer_taux(
    stats_a: dict[str, Any],
    stats_b: dict[str, Any],
    nom_a: str,
    nom_b: str,
) -> html.P:
    """Compare les taux de mortalité des deux territoires.

    Args:
        stats_a (dict[str, Any]): Statistiques du territoire A.
        stats_b (dict[str, Any]): Statistiques du territoire B.
        nom_a (str): Nom du territoire A.
        nom_b (str): Nom du territoire B.

    Returns:
        html.P: Paragraphe HTML comparant les taux.
    """
    taux_a = stats_a["taux"]
    taux_b = stats_b["taux"]
    pct_a = formater_pourcentage(taux_a)
    pct_b = formater_pourcentage(taux_b)
    if taux_a >= taux_b > 0:
        ratio = ",".join(f"{taux_a / taux_b:.1f}".split("."))
        return html.P(
            [
                f"{nom_a} enregistre un taux de ",
                chiffre(formater_taux(taux_a)),
                f" pour 1 000 habitants ({pct_a}), soit ",
                chiffre(f"{ratio} fois"),
                f" celui de {nom_b} (",
                chiffre(formater_taux(taux_b)),
                f" pour 1 000 ({pct_b})).",
            ]
        )
    if taux_b > taux_a > 0:
        ratio = ",".join(f"{taux_b / taux_a:.1f}".split("."))
        return html.P(
            [
                f"{nom_b} enregistre un taux de ",
                chiffre(formater_taux(taux_b)),
                f" pour 1 000 habitants ({pct_b}), soit ",
                chiffre(f"{ratio} fois"),
                f" celui de {nom_a} (",
                chiffre(formater_taux(taux_a)),
                f" pour 1 000 ({pct_a})).",
            ]
        )
    return html.P(
        f"Les deux territoires présentent un taux similaire, "
        f"autour de {formater_taux(taux_a)} pour 1 000 habitants "
        f"({pct_a})."
    )


def _comparer_annees(
    stats_a: dict[str, Any],
    stats_b: dict[str, Any],
    nom_a: str,
    nom_b: str,
) -> html.P:
    """Compare l'année record et la part des pertes en 1914.

    Args:
        stats_a (dict[str, Any]): Statistiques du territoire A.
        stats_b (dict[str, Any]): Statistiques du territoire B.
        nom_a (str): Nom du territoire A.
        nom_b (str): Nom du territoire B.

    Returns:
        html.P: Paragraphe HTML comparant les profils chronologiques.
    """
    annee_a = stats_a.get("annee_max") or 1914
    annee_b = stats_b.get("annee_max") or 1914
    part_1914_a = f"{stats_a['part_1914']:.1f} %".replace(".", ",")
    part_1914_b = f"{stats_b['part_1914']:.1f} %".replace(".", ",")
    return html.P(
        [
            "L'année la plus meurtrière est ",
            chiffre(str(annee_a)),
            f" pour {nom_a} (qui concentre ",
            chiffre(part_1914_a),
            " de ses pertes en 1914) et ",
            chiffre(str(annee_b)),
            f" pour {nom_b} (avec ",
            chiffre(part_1914_b),
            " de ses pertes en 1914).",
        ]
    )


def _comparer_ruralite(
    stats_a: dict[str, Any],
    stats_b: dict[str, Any],
    nom_a: str,
    nom_b: str,
) -> html.P:
    """Compare la part rurale des deux territoires.

    Args:
        stats_a (dict[str, Any]): Statistiques du territoire A.
        stats_b (dict[str, Any]): Statistiques du territoire B.
        nom_a (str): Nom du territoire A.
        nom_b (str): Nom du territoire B.

    Returns:
        html.P: Paragraphe HTML comparant la ruralité.
    """
    rur_a = stats_a["part_rurale"]
    rur_b = stats_b["part_rurale"]
    ecart = ",".join(f"{abs(rur_a - rur_b):.1f}".split("."))
    rur_a_str = ",".join(f"{rur_a:.1f}".split(".")) + " %"
    rur_b_str = ",".join(f"{rur_b:.1f}".split(".")) + " %"
    return html.P(
        [
            (
                "La part de population vivant dans des communes de moins de "
                "2 000 habitants s'élève à "
            ),
            chiffre(rur_a_str),
            f" pour {nom_a} contre ",
            chiffre(rur_b_str),
            f" pour {nom_b}, soit un écart de ",
            chiffre(f"{ecart} points"),
            ".",
        ]
    )


def interpreter_face_a_face(
    stats_a: dict[str, Any],
    stats_b: dict[str, Any],
    nom_a: str,
    nom_b: str,
) -> list[html.P]:
    """Rédige l'observation comparative entre deux territoires.

    Args:
        stats_a (dict[str, Any]): Statistiques du territoire A.
        stats_b (dict[str, Any]): Statistiques du territoire B.
        nom_a (str): Libellé du territoire A.
        nom_b (str): Libellé du territoire B.

    Returns:
        list[html.P]: Liste de blocs Dash pour l'observation.
    """
    code_a = str(stats_a.get("code", ""))
    code_b = str(stats_b.get("code", ""))
    if code_a == code_b:
        return [
            html.P(
                f"Vous comparez {nom_a} à lui-même. Choisissez deux "
                "territoires distincts pour mettre en regard leurs pertes "
                "et leur structure démographique."
            )
        ]

    paragraphes: list[html.P] = []
    alerte = _alerte_alsace(code_a, code_b, nom_a, nom_b)
    if alerte is not None:
        paragraphes.append(alerte)

    paragraphes.append(_comparer_taux(stats_a, stats_b, nom_a, nom_b))
    paragraphes.append(_comparer_annees(stats_a, stats_b, nom_a, nom_b))
    paragraphes.append(_comparer_ruralite(stats_a, stats_b, nom_a, nom_b))
    paragraphes.append(
        html.P(
            "La part rurale explique une large part des disparités "
            "d'exposition aux combats, mais l'écart est en partie dû au biais "
            "naissance/résidence (un Lozérien installé à Paris est compté "
            "en Lozère)."
        )
    )
    return paragraphes


def creer_panneau_face_a_face(
    departements: list[str],
    contours_departements: dict[str, dict[str, Any]] | None = None,
) -> html.Section:
    """Crée le panneau comparatif Face à face entre deux territoires.

    Args:
        departements (list[str]): Liste des codes de département.
        contours_departements (dict[str, dict[str, Any]] | None): Contours
            pour les libellés de départements.

    Returns:
        html.Section: Section HTML stylisée pour le face-à-face.
    """
    options = options_territoires(departements, contours_departements)
    return html.Section(
        [
            html.H2("Face à face : deux territoires côte à côte"),
            html.P(
                "Comparez directement deux départements, ou un département et "
                "la France entière, selon leurs pertes annuelles et leur "
                "profil démographique.",
                className="note",
            ),
            html.Div(
                [
                    html.Div(
                        [
                            html.Label(
                                "Territoire A", htmlFor=ID_TERRITOIRE_A
                            ),
                            dcc.Dropdown(
                                id=ID_TERRITOIRE_A,
                                options=options,
                                value=DEFAUT_TERRITOIRE_A,
                                clearable=False,
                            ),
                        ],
                        className="selecteur-territoire",
                    ),
                    html.Div(
                        [
                            html.Label(
                                "Territoire B", htmlFor=ID_TERRITOIRE_B
                            ),
                            dcc.Dropdown(
                                id=ID_TERRITOIRE_B,
                                options=options,
                                value=DEFAUT_TERRITOIRE_B,
                                clearable=False,
                            ),
                        ],
                        className="selecteur-territoire",
                    ),
                ],
                className="face-selecteurs",
            ),
            html.Div(id=ID_CHIFFRES_FACE),
            html.Div(
                [
                    html.Div(
                        dcc.Graph(
                            id=ID_GRAPH_ANNEES_FACE,
                            config=CONFIG_GRAPHIQUE,
                            style={"height": "100%"},
                        ),
                        className="graphique",
                    ),
                    html.Div(
                        dcc.Graph(
                            id=ID_GRAPH_TRANCHES_FACE,
                            config=CONFIG_GRAPHIQUE,
                            style={"height": "100%"},
                        ),
                        className="graphique",
                    ),
                ],
                className="grille-graphiques-face",
            ),
            creer_observation("", ID_OBS_FACE),
        ],
        className="bloc bloc-face-a-face",
    )
