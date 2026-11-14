"""Tests des composants de src/components/."""

from typing import Any

import pandas as pd
import pytest
from dash import dcc

from src.components.barres_tranches import creer_barres_tranches
from src.components.carte import (
    CENTRE_FRANCE,
    PALETTE,
    ZOOM_DEPARTEMENT,
    ZOOM_DETAIL,
    ZOOM_FRANCE,
    couleur,
    couleurs_par_mois,
    creer_carte,
    creer_contours,
    dictionnaire_departements,
    libelle_mois,
    pas_mensuel,
    taux_departements,
)
from src.components.filtres import (
    ID_DEPARTEMENTS,
    creer_filtres,
    libelle_departement,
)
from src.components.histogramme import creer_histogramme
from src.components.morts_par_annee import creer_morts_par_annee
from src.components.navbar import PAGES, creer_navbar
from src.components.ruralite import creer_ruralite
from src.utils.common_functions import morts_par_mois


def test_carte(
    communes: pd.DataFrame, contours: dict[str, dict[str, Any]]
) -> None:
    """La carte vise la France, avec les contours et une légende titrée.

    Args:
        communes (pd.DataFrame): Communes de test.
        contours (dict[str, dict[str, Any]]): Contours de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    carte = creer_carte(communes, contours)
    assert carte.location == [CENTRE_FRANCE["lat"], CENTRE_FRANCE["lon"]]
    assert carte.options["zoom"] == ZOOM_FRANCE
    page = carte.get_root().render()
    assert "Cherbourg" in page
    assert "Morts pour la France pour 1 000 habitants de 1911" in page


def test_carte_recentree(
    communes: pd.DataFrame, contours: dict[str, dict[str, Any]]
) -> None:
    """Recentrée, la carte vise le milieu des communes affichées.

    Args:
        communes (pd.DataFrame): Communes de test.
        contours (dict[str, dict[str, Any]]): Contours de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    carte = creer_carte(communes.iloc[[1, 3]], contours, recentrer=True)
    # Milieu de Cherbourg (49.64, -1.62) et de L'Abergement (46.15, 4.93)
    assert carte.location == pytest.approx([47.895, 1.655])
    assert carte.options["zoom"] == ZOOM_DEPARTEMENT


def test_contours(
    communes: pd.DataFrame, contours: dict[str, dict[str, Any]]
) -> None:
    """Un contour par commune, avec ce qu'affiche l'infobulle.

    Args:
        communes (pd.DataFrame): Communes de test.
        contours (dict[str, dict[str, Any]]): Contours de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    geojson = creer_contours(communes, contours)
    assert len(geojson["features"]) == 4
    paris = geojson["features"][0]
    assert paris["geometry"] == contours["75056"]
    assert paris["properties"]["pop_1911"] == "2 888 110"
    assert paris["properties"]["taux"] == "24.2"
    assert paris["properties"]["couleur_commune"] == PALETTE[2]


def test_taux_departements(communes: pd.DataFrame) -> None:
    """Le taux d'un département est pondéré par la population de ses
    communes.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    communes.loc[3, "departement"] = "50"
    taux = taux_departements(communes)
    # (1 350 + 20) morts pour (47 924 + 400) habitants
    assert taux["50"] == pytest.approx(28.35, abs=0.01)
    assert taux["75"] == pytest.approx(24.24, abs=0.01)


def test_dictionnaire_departements(communes: pd.DataFrame) -> None:
    """Le dictionnaire associe à chaque département sa couleur et son taux.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    communes.loc[3, "departement"] = "50"
    departements = dictionnaire_departements(communes)
    assert departements["50"]["couleur"] == PALETTE[2]
    assert departements["50"]["taux"] == "28.4"
    assert departements["75"]["taux"] == "24.2"


def test_contours_couleur_departement(
    communes: pd.DataFrame, contours: dict[str, dict[str, Any]]
) -> None:
    """Deux communes d'un même département partagent le style de leur
    département dans le dictionnaire JavaScript.

    Args:
        communes (pd.DataFrame): Communes de test.
        contours (dict[str, dict[str, Any]]): Contours de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    communes.loc[3, "departement"] = "50"
    deps = dictionnaire_departements(communes)
    assert deps["50"]["taux"] == "28.4"
    assert deps["50"]["couleur"] == PALETTE[2]
    proprietes = {
        element["properties"]["nom"]: element["properties"]
        for element in creer_contours(communes, contours)["features"]
    }
    assert proprietes["L'Abergement"]["taux"] == "50.0"
    # De près, chaque commune reprend la couleur de son propre taux
    assert proprietes["L'Abergement"]["couleur_commune"] == PALETTE[5]
    assert proprietes["Cherbourg"]["couleur_commune"] == PALETTE[2]


def test_carte_detail_au_zoom(
    communes: pd.DataFrame, contours: dict[str, dict[str, Any]]
) -> None:
    """À partir de ZOOM_DETAIL, la carte passe aux couleurs des communes.

    Args:
        communes (pd.DataFrame): Communes de test.
        contours (dict[str, dict[str, Any]]): Contours de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    page = creer_carte(communes, contours).get_root().render()
    assert f"getZoom() >= {ZOOM_DETAIL}" in page
    assert "couleur_commune" in page


def test_contours_absents(
    communes: pd.DataFrame, contours: dict[str, dict[str, Any]]
) -> None:
    """Une commune sans contour connu est simplement laissée de côté.

    Args:
        communes (pd.DataFrame): Communes de test.
        contours (dict[str, dict[str, Any]]): Contours de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    del contours["50129"]
    assert len(creer_contours(communes, contours)["features"]) == 3


def test_couleur() -> None:
    """Une couleur par tranche de 10, la plus foncée au-delà de 80.

    Returns:
        None: Aucune valeur renvoyée.
    """
    assert couleur(0) == PALETTE[0]
    assert couleur(9.9) == PALETTE[0]
    assert couleur(10) == PALETTE[1]
    assert couleur(79.9) == PALETTE[-1]
    assert couleur(175) == PALETTE[-1]


def test_histogramme(communes: pd.DataFrame) -> None:
    """L'histogramme a des axes nommés.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    figure = creer_histogramme(communes)
    titre_attendu = "Morts pour 1 000 habitants de 1911"
    assert figure.layout.xaxis.title.text == titre_attendu
    assert figure.layout.yaxis.title.text == "Nombre de communes"
    # Sans taux national, aucune ligne n'est tracée
    assert not figure.layout.shapes


def test_histogramme_taux_national(communes: pd.DataFrame) -> None:
    """Le taux national est marqué par une ligne verticale.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    figure = creer_histogramme(communes, 30.3)
    assert figure.layout.shapes[0].x0 == 30.3


def test_morts_par_annee(soldats: pd.DataFrame) -> None:
    """Une barre par année de la guerre.

    Args:
        soldats (pd.DataFrame): Soldats de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    figure = creer_morts_par_annee(soldats)
    assert list(figure.data[0].x) == [1914, 1915, 1916, 1917, 1918, 1919]


def test_graphiques_vides(
    communes: pd.DataFrame,
    soldats: pd.DataFrame,
    contours: dict[str, dict[str, Any]],
) -> None:
    """Un filtre qui ne garde aucune commune ne fait pas planter.

    Args:
        communes (pd.DataFrame): Communes de test.
        soldats (pd.DataFrame): Soldats de test.
        contours (dict[str, dict[str, Any]]): Contours de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    aucune = communes.iloc[0:0]
    carte = creer_carte(aucune, contours, recentrer=True)
    assert carte.get_root().render()
    # Sans commune, la carte recentrée reste sur toute la France
    assert carte.options["zoom"] == ZOOM_FRANCE
    assert len(creer_histogramme(aucune).data[0].x) == 0
    assert list(creer_barres_tranches(aucune).data[0].y) == [0, 0, 0, 0]
    assert len(creer_ruralite(aucune).data[0].x) == 0
    annees = creer_morts_par_annee(soldats.iloc[0:0])
    assert list(annees.data[0].y) == [0, 0, 0, 0, 0, 0]


def test_creer_ruralite(communes: pd.DataFrame) -> None:
    """Le graphique de ruralité trace les départements et une tendance.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    figure = creer_ruralite(communes)
    assert len(figure.data) >= 1
    # Trace 0 : points des départements
    assert len(figure.data[0].x) == 4
    assert figure.layout.xaxis.title.text == (
        "Part en communes < 2 000 hab. (%)"
    )
    assert figure.layout.yaxis.title.text == "Morts pour 1 000 habitants"


def test_creer_ruralite_vide(communes: pd.DataFrame) -> None:
    """Une table vide génère un nuage vide sans exception.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    figure = creer_ruralite(communes.iloc[0:0])
    assert len(figure.data[0].x) == 0
    assert figure.layout.xaxis.range == (0, 100)
    assert figure.layout.yaxis.range == (0, 60)


def test_ruralite_droite_tendance_et_correlation() -> None:
    """Vérifie le tracé de la régression OLS et l'annotation de corrélation.

    Returns:
        None: Aucune valeur renvoyée.
    """
    # 4 départements avec des parts rurales et taux contrastés
    df = pd.DataFrame(
        [
            # Dép 01: 100% rural, taux = 40
            {
                "code_insee": "01001",
                "departement": "01",
                "pop_1911": 1000,
                "morts": 40,
            },
            # Dép 02: 100% rural, taux = 30
            {
                "code_insee": "02001",
                "departement": "02",
                "pop_1911": 1000,
                "morts": 30,
            },
            # Dép 75: 0% rural, taux = 20
            {
                "code_insee": "75001",
                "departement": "75",
                "pop_1911": 50000,
                "morts": 1000,
            },
            # Dép 69: 25% rural, taux = 25
            {
                "code_insee": "69001",
                "departement": "69",
                "pop_1911": 1000,
                "morts": 25,
            },
            {
                "code_insee": "69002",
                "departement": "69",
                "pop_1911": 3000,
                "morts": 75,
            },
        ]
    )
    fig = creer_ruralite(df)
    # Trace 0 = nuage scatter, Trace 1 = droite de régression OLS
    assert len(fig.data) == 2
    trace_ols = fig.data[1]
    assert trace_ols.name == "Tendance"
    assert trace_ols.mode == "lines"
    assert trace_ols.line.dash == "dot"
    # Vérification présence de l'annotation de corrélation
    annotations = [
        str(a.text)
        for a in fig.layout.annotations
        if "Corrélation" in str(a.text)
    ]
    assert len(annotations) == 1
    assert "r = +" in annotations[0]

    # Cas avec 1 seul département : pas de droite de tendance
    df_un_dep = df[df["departement"] == "01"]
    fig_un = creer_ruralite(df_un_dep)
    assert len(fig_un.data) == 1
    assert not fig_un.layout.annotations


def test_barres_tranches(communes: pd.DataFrame) -> None:
    """Une barre par taille de commune, de la plus petite à la plus grande.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    figure = creer_barres_tranches(communes)
    assert list(figure.data[0].x) == [
        "Moins de 500 hab.",
        "500 à 2 000 hab.",
        "2 000 à 10 000 hab.",
        "Plus de 10 000 hab.",
    ]
    assert figure.layout.yaxis.title.text == "Morts pour 1 000 habitants"


def test_libelle_departement() -> None:
    """Le zéro est remis devant les codes à un chiffre seulement.

    Returns:
        None: Aucune valeur renvoyée.
    """
    assert libelle_departement("1") == "01"
    assert libelle_departement("75") == "75"
    assert libelle_departement("2A") == "2A"


def test_filtres_tries() -> None:
    """Les départements sont triés comme on les lit : 01, 02, 10.

    Returns:
        None: Aucune valeur renvoyée.
    """
    filtres = creer_filtres(["10", "2", "1"])
    menu = next(
        enfant
        for enfant in filtres.children
        if isinstance(enfant, dcc.Dropdown)
        and getattr(enfant, "id", None) == ID_DEPARTEMENTS
    )
    options = getattr(menu, "options", [])
    assert [option["label"] for option in options] == ["01", "02", "10"]


def test_navbar() -> None:
    """Un lien par page, seul celui de la page affichée est mis en valeur.

    Returns:
        None: Aucune valeur renvoyée.
    """
    liens = creer_navbar("/about").children[1].children
    assert [lien.href for lien in liens] == list(PAGES)
    assert [lien.className for lien in liens] == ["", "", "lien-actif"]


def test_libelle_mois() -> None:
    """Le panneau affiche les mois en toutes lettres.

    Returns:
        None: Aucune valeur renvoyée.
    """
    assert libelle_mois("1914-08") == "août 1914"
    assert libelle_mois("1919-12") == "décembre 1919"


def test_pas_mensuel_sans_mort() -> None:
    """Sans aucun mort, l'échelle garde une largeur non nulle.

    Returns:
        None: Aucune valeur renvoyée.
    """
    tableau = pd.DataFrame({"taux": [0.0, 0.0]})
    assert pas_mensuel(tableau) == 1.0 / len(PALETTE)


def test_couleurs_par_mois() -> None:
    """Chaque département reçoit une couleur par mois, dans l'ordre des
    mois, la dernière au-delà du haut de l'échelle.

    Returns:
        None: Aucune valeur renvoyée.
    """
    tableau = pd.DataFrame(
        {
            "departement": ["50", "50", "75"],
            "mois": ["1914-09", "1914-08", "1914-08"],
            "taux": [0.0, 15.0, 2.5],
        }
    )
    couleurs = couleurs_par_mois(tableau, pas=1.0)
    # Août avant septembre, même si le tableau est dans le désordre
    assert couleurs["50"] == [PALETTE[-1], PALETTE[0]]
    assert couleurs["75"] == [PALETTE[2]]


def test_carte_avec_animation(
    communes: pd.DataFrame,
    soldats: pd.DataFrame,
    contours: dict[str, dict[str, Any]],
) -> None:
    """Avec les morts de chaque mois, la carte reçoit le panneau de lecture,
    d'août 1914 à décembre 1919.

    Args:
        communes (pd.DataFrame): Communes de test.
        soldats (pd.DataFrame): Soldats de test.
        contours (dict[str, dict[str, Any]]): Contours de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    carte = creer_carte(
        communes, contours, morts_du_mois=morts_par_mois(soldats, communes)
    )
    page = carte.get_root().render()
    assert "animation-mois" in page
    assert "Bilan 1914-1919" in page
    assert "ao\\u00fbt 1914" in page
    assert "d\\u00e9cembre 1919" in page


def test_carte_sans_animation(
    communes: pd.DataFrame, contours: dict[str, dict[str, Any]]
) -> None:
    """Sans les morts de chaque mois, la carte reste celle du bilan.

    Args:
        communes (pd.DataFrame): Communes de test.
        contours (dict[str, dict[str, Any]]): Contours de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    page = creer_carte(communes, contours).get_root().render()
    assert "animation-mois" not in page
