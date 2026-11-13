"""Tests du filtrage et des calculs de src/utils/common_functions.py."""

import datetime
import gzip
import json
from pathlib import Path

import pandas as pd
import pytest

import config
from src.utils.common_functions import (
    afficher_etape,
    filtrer_communes,
    filtrer_morts,
    formater_duree,
    formater_message,
    lire_contours_departements,
    liste_des_mois,
    morts_par_annee,
    morts_par_mois,
    ruralite_par_departement,
    separer_milliers,
    simplifier_anneau,
    simplifier_coordonnees,
    taux_global,
    taux_par_tranche,
)

TOUTES = list(config.TRANCHES_POPULATION)


def test_filtrer_sans_filtre(communes: pd.DataFrame) -> None:
    """Toutes les tailles cochées et aucun département : tout est gardé.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    assert len(filtrer_communes(communes, [], TOUTES, False)) == 4


def test_filtrer_aucune_tranche(communes: pd.DataFrame) -> None:
    """Aucune taille cochée : aucune commune n'est gardée.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    assert filtrer_communes(communes, [], [], False).empty


def test_filtrer_departements(communes: pd.DataFrame) -> None:
    """Seuls les départements choisis sont gardés.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    resultat = filtrer_communes(communes, ["50", "1"], TOUTES, False)
    assert resultat["nom"].tolist() == ["Cherbourg", "L'Abergement"]


def test_filtrer_tranches(communes: pd.DataFrame) -> None:
    """Les tranches choisies s'additionnent.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    resultat = filtrer_communes(
        communes, [], ["Moins de 500 hab.", "Plus de 10 000 hab."], False
    )
    assert resultat["nom"].tolist() == [
        "Paris",
        "Cherbourg",
        "Strasbourg",
        "L'Abergement",
    ]
    resultat = filtrer_communes(communes, [], ["Moins de 500 hab."], False)
    assert resultat["nom"].tolist() == ["L'Abergement"]


def test_filtrer_borne_de_tranche() -> None:
    """Une commune de 500 habitants est dans la tranche du dessus.

    Returns:
        None: Aucune valeur renvoyée.
    """
    commune = pd.DataFrame({"pop_1911": [500], "annexee_1914": [False]})
    assert filtrer_communes(commune, [], ["Moins de 500 hab."], False).empty
    assert len(filtrer_communes(commune, [], ["500 à 2 000 hab."], False)) == 1


def test_filtrer_annexees(communes: pd.DataFrame) -> None:
    """L'Alsace-Moselle est retirée quand on le demande.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    resultat = filtrer_communes(communes, [], TOUTES, True)
    assert "Strasbourg" not in resultat["nom"].tolist()
    assert len(resultat) == 3


def test_taux_par_tranche(communes: pd.DataFrame) -> None:
    """Chaque tranche additionne ses morts et ses habitants.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    resultat = taux_par_tranche(communes).set_index("tranche")
    assert resultat["taux"]["Moins de 500 hab."] == 50.0
    # Paris, Cherbourg et Strasbourg : 74 350 morts pour 3 114 925 habitants
    assert resultat["communes"]["Plus de 10 000 hab."] == 3
    taux_villes = resultat["taux"]["Plus de 10 000 hab."]
    assert taux_villes == pytest.approx(23.87, abs=0.01)


def test_taux_par_tranche_vide(communes: pd.DataFrame) -> None:
    """Les quatre tranches restent, avec un taux nul, même sans commune.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    resultat = taux_par_tranche(communes.iloc[0:0])
    assert len(resultat) == 4
    assert (resultat["taux"] == 0).all()


def test_taux_global(communes: pd.DataFrame) -> None:
    """Le taux global est pondéré par la population, et vaut 0 sans commune.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    assert taux_global(communes.iloc[[1, 3]]) == pytest.approx(28.35, abs=0.01)
    assert taux_global(communes.iloc[0:0]) == 0.0


def test_filtrer_morts(communes: pd.DataFrame, soldats: pd.DataFrame) -> None:
    """Seuls les soldats nés dans les communes affichées sont gardés.

    Args:
        communes (pd.DataFrame): Communes de test.
        soldats (pd.DataFrame): Soldats de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    assert len(filtrer_morts(soldats, communes)) == 5
    assert len(filtrer_morts(soldats, communes.iloc[[1]])) == 2
    sans_annexees = filtrer_communes(communes, [], TOUTES, True)
    codes = filtrer_morts(soldats, sans_annexees)["code_insee"].tolist()
    assert "67482" not in codes


def test_barres_suivent_les_filtres(
    communes: pd.DataFrame, soldats: pd.DataFrame
) -> None:
    """Sans l'Alsace-Moselle, les barres comptent les soldats des communes
    affichées dont l'année de décès est connue.

    Args:
        communes (pd.DataFrame): Communes de test.
        soldats (pd.DataFrame): Soldats de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    selection = filtrer_communes(communes, [], TOUTES, True)
    morts = filtrer_morts(soldats, selection)
    # Paris, Cherbourg (deux) et L'Abergement, dont un sans année de décès
    assert len(morts) == 4
    assert morts_par_annee(morts)["morts"].sum() == 3


def test_morts_par_annee(soldats: pd.DataFrame) -> None:
    """Une ligne par année de 1914 à 1919, même les années sans mort.

    Args:
        soldats (pd.DataFrame): Soldats de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    resultat = morts_par_annee(soldats)
    assert resultat["annee"].tolist() == [1914, 1915, 1916, 1917, 1918, 1919]
    assert resultat["morts"].tolist() == [1, 2, 1, 0, 1, 0]


def test_liste_des_mois() -> None:
    """Les mois vont d'août 1914 à décembre 1919, sans trou.

    Returns:
        None: Aucune valeur renvoyée.
    """
    mois = liste_des_mois()
    assert mois[0] == "1914-08"
    assert mois[1] == "1914-09"
    assert mois[-1] == "1919-12"
    # 5 mois en 1914, puis 12 par an de 1915 à 1919
    assert len(mois) == 5 + 5 * 12


def test_morts_par_mois(communes: pd.DataFrame, soldats: pd.DataFrame) -> None:
    """Chaque département a une ligne par mois, même sans mort, et son taux
    est rapporté à sa population de 1911.

    Args:
        communes (pd.DataFrame): Communes de test.
        soldats (pd.DataFrame): Soldats de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    tableau = morts_par_mois(soldats, communes)
    # 4 départements dans les communes, 65 mois chacun
    assert len(tableau) == 4 * 65
    manche = tableau[tableau["departement"] == "50"].set_index("mois")
    # Cherbourg : deux morts en mars 1915, pour 47 924 habitants
    assert manche.loc["1915-03", "morts"] == 2
    assert manche.loc["1915-03", "taux"] == pytest.approx(10_000 * 2 / 47_924)
    assert manche.loc["1915-04", "morts"] == 0
    # Le soldat sans date et celui né hors des communes ne comptent pas
    assert tableau["morts"].sum() == 4


def test_simplifier_anneau() -> None:
    """Arrondit à 3 décimales et supprime les doublons consécutifs.

    Returns:
        None: Aucune valeur renvoyée.
    """
    anneau = [
        [2.123456, 48.123456],
        [2.123456, 48.123456],  # doublon consécutif
        [2.200000, 48.200000],
        [2.300000, 48.300000],
        [2.123456, 48.123456],  # fermeture
    ]
    simplifie = simplifier_anneau(anneau)
    assert simplifie == [
        [2.123, 48.123],
        [2.2, 48.2],
        [2.3, 48.3],
        [2.123, 48.123],
    ]


def test_simplifier_coordonnees() -> None:
    """Simplifie les types Point, Polygon et MultiPolygon.

    Returns:
        None: Aucune valeur renvoyée.
    """
    point = {"type": "Point", "coordinates": [2.123456, 48.123456]}
    assert simplifier_coordonnees(point)["coordinates"] == [2.123, 48.123]

    poly = {
        "type": "Polygon",
        "coordinates": [
            [
                [1.0001, 2.0001],
                [1.0001, 2.0001],
                [2.0, 3.0],
                [3.0, 4.0],
                [1.0001, 2.0001],
            ]
        ],
    }
    res_poly = simplifier_coordonnees(poly)
    assert res_poly["coordinates"][0] == [
        [1.0, 2.0],
        [2.0, 3.0],
        [3.0, 4.0],
        [1.0, 2.0],
    ]


def test_ruralite_par_departement(communes: pd.DataFrame) -> None:
    """Calcule la part rurale (< 2 000 hab.) et le taux par département.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    resultat = ruralite_par_departement(communes).set_index("departement")
    # L'Abergement (01) compte 400 hab. < 2 000 : 100 % rural
    assert resultat.loc["1", "pop_rurale"] == 400
    assert resultat.loc["1", "part_rurale"] == pytest.approx(100.0)
    assert resultat.loc["1", "taux"] == pytest.approx(50.0)
    # Cherbourg (50) compte 47 924 hab. >= 2 000 : 0 % rural
    assert resultat.loc["50", "pop_rurale"] == 0
    assert resultat.loc["50", "part_rurale"] == pytest.approx(0.0)
    assert resultat.loc["50", "taux"] == pytest.approx(28.17, abs=0.01)


def test_separer_milliers() -> None:
    """Formate un entier avec une espace fine entre les milliers.

    Returns:
        None: Aucune valeur renvoyée.
    """
    assert separer_milliers(2888110) == "2 888 110"
    assert separer_milliers(123) == "123"


def test_ruralite_par_departement_vide(communes: pd.DataFrame) -> None:
    """Une sélection vide renvoie les colonnes de ruralité attendues.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    vide = communes.iloc[0:0]
    resultat = ruralite_par_departement(vide)
    assert resultat.empty
    assert len(resultat.columns) == 6
    assert {"part_rurale", "taux", "pop_rurale"}.issubset(resultat.columns)


def test_lire_contours_departements(tmp_path: Path) -> None:
    """Les codes sont normalisés et 69D/69M fusionnés en MultiPolygon.

    Args:
        tmp_path (Path): Répertoire temporaire de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    geojson_simule = {
        "type": "FeatureCollection",
        "features": [
            {
                "properties": {"code": "01", "nom": "Ain"},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[5.0, 46.0], [5.1, 46.0], [5.0, 46.0]]],
                },
            },
            {
                "properties": {"code": "69D", "nom": "Rhône"},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[4.5, 45.7], [4.6, 45.7], [4.5, 45.7]]],
                },
            },
            {
                "properties": {"code": "69M", "nom": "Lyon"},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[4.8, 45.7], [4.9, 45.7], [4.8, 45.7]]],
                },
            },
            {
                "properties": {"code": "2A", "nom": "Corse-du-Sud"},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[8.7, 41.9], [8.8, 41.9], [8.7, 41.9]]],
                },
            },
        ],
    }
    chemin = Path(str(tmp_path)) / "deps.geojson.gz"
    with gzip.open(chemin, "wt", encoding="utf8") as f:
        json.dump(geojson_simule, f)

    contours = lire_contours_departements(chemin)
    assert "1" in contours
    assert "01" not in contours
    assert "2A" in contours
    assert "69" in contours
    assert "69D" not in contours
    assert "69M" not in contours
    assert contours["69"]["type"] == "MultiPolygon"
    assert len(contours["69"]["coordinates"]) == 2


def test_formater_message_date_fixe() -> None:
    """La ligne formatée contient l'heure HH:MM:SS et le message.

    Returns:
        None: Aucune valeur renvoyée.
    """
    date = datetime.datetime(1916, 2, 21, 7, 15, 0)
    message = "Début de la bataille de Verdun"
    ligne = formater_message(message, date)
    assert "07:15:00" in ligne
    assert message in ligne


def test_afficher_etape_when_explicite() -> None:
    """La ligne renvoyée est égale à formater_message avec la même date.

    Returns:
        None: Aucune valeur renvoyée.
    """
    date = datetime.datetime(1916, 2, 21, 7, 15, 0)
    message = "Préparation de l'artillerie"
    ligne = afficher_etape(message, date)
    assert ligne == formater_message(message, date)


def test_afficher_etape_dates_differentes() -> None:
    """Deux dates distinctes produisent deux lignes différentes.

    Returns:
        None: Aucune valeur renvoyée.
    """
    date_1 = datetime.datetime(1916, 2, 21, 7, 15, 0)
    date_2 = datetime.datetime(1916, 2, 21, 7, 15, 5)
    message = "Progression du front"
    ligne_1 = afficher_etape(message, date_1)
    ligne_2 = afficher_etape(message, date_2)
    assert ligne_1 != ligne_2


def test_afficher_etape_sans_when() -> None:
    """Sans date spécifiée, la ligne renvoyée contient le message.

    Returns:
        None: Aucune valeur renvoyée.
    """
    message = "Étape en cours"
    ligne = afficher_etape(message)
    assert message in ligne


def test_formater_duree() -> None:
    """La durée est arrondie au dixième avec une virgule décimale.

    Returns:
        None: Aucune valeur renvoyée.
    """
    assert formater_duree(12.34) == "12,3"
    assert formater_duree(0.0) == "0,0"
