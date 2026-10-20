"""Données de test partagées entre les fichiers de tests."""

import pandas as pd
import pytest


@pytest.fixture
def communes() -> pd.DataFrame:
    """Quatre communes de tailles et de départements différents."""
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


@pytest.fixture
def soldats() -> pd.DataFrame:
    """Cinq soldats, dont un né en Alsace et un sans date de décès."""
    return pd.DataFrame(
        {
            "departement": ["75", "50", "50", "67", "1"],
            "annee_deces": [1914.0, 1915.0, 1915.0, 1918.0, None],
            "age": [20.0, 27.0, 30.0, 35.0, None],
        }
    )
