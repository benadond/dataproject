"""Données de test partagées entre les fichiers de tests."""

from typing import Any

import pandas as pd
import pytest


@pytest.fixture
def communes() -> pd.DataFrame:
    """Quatre communes de tailles et de départements différents.

    Returns:
        pd.DataFrame: DataFrame de communes de test.
    """
    return pd.DataFrame(
        {
            "code_insee": ["75056", "50129", "67482", "01001"],
            "nom": ["Paris", "Cherbourg", "Strasbourg", "L'Abergement"],
            "departement": ["75", "50", "67", "1"],
            "pop_1911": [2_888_110, 47_924, 178_891, 400],
            "lat": [48.86, 49.64, 48.58, 46.15],
            "lon": [2.34, -1.62, 7.75, 4.93],
            "morts": [70_000, 1_350, 3_000, 20],
            "taux": [24.2, 28.2, 16.8, 50.0],
            "annexee_1914": [False, False, True, False],
        }
    )


def carre(lon: float, lat: float) -> dict[str, Any]:
    """Un petit carré autour d'un point, en guise de contour de commune.

    Args:
        lon (float): Longitude du centre.
        lat (float): Latitude du centre.

    Returns:
        dict[str, Any]: Géométrie GeoJSON Polygon de test.
    """
    coins = [(-0.1, -0.1), (0.1, -0.1), (0.1, 0.1), (-0.1, 0.1), (-0.1, -0.1)]
    return {
        "type": "Polygon",
        "coordinates": [[[lon + dx, lat + dy] for dx, dy in coins]],
    }


@pytest.fixture
def contours() -> dict[str, dict[str, Any]]:
    """Le contour des quatre communes de test.

    Returns:
        dict[str, dict[str, Any]]: Dictionnaire des géométries par code INSEE.
    """
    return {
        "75056": carre(2.34, 48.86),
        "50129": carre(-1.62, 49.64),
        "67482": carre(7.75, 48.58),
        "01001": carre(4.93, 46.15),
    }


@pytest.fixture
def contours_departements() -> dict[str, dict[str, Any]]:
    """Le contour des départements de test.

    Returns:
        dict[str, dict[str, Any]]: Dictionnaire des géométries par code dep.
    """
    return {
        "75": {**carre(2.34, 48.86), "nom": "Paris"},
        "50": {**carre(-1.62, 49.64), "nom": "Manche"},
        "67": {**carre(7.75, 48.58), "nom": "Bas-Rhin"},
        "1": {**carre(4.93, 46.15), "nom": "Ain"},
    }


@pytest.fixture
def soldats() -> pd.DataFrame:
    """Six soldats : un né en Alsace, un sans date de décès et un né dans
    une commune absente de la table des communes.

    Returns:
        pd.DataFrame: DataFrame d'échantillons de soldats.
    """
    return pd.DataFrame(
        {
            "code_insee": [
                "75056",
                "50129",
                "50129",
                "67482",
                "01001",
                "14118",
            ],
            "departement": ["75", "50", "50", "67", "1", "14"],
            "annee_deces": [1914.0, 1915.0, 1915.0, 1918.0, None, 1916.0],
            "mois_deces": [8.0, 3.0, 3.0, 11.0, None, 7.0],
            "age": [20.0, 27.0, 30.0, 35.0, None, 22.0],
        }
    )
