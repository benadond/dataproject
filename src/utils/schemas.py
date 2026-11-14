"""Schémas Pydantic pour la validation des données (redirection)."""

import pandas as pd

from src.schemas import CommuneSchema, valider_communes


def valider_echantillon_communes(
    communes: pd.DataFrame, taille_echantillon: int = 100
) -> bool:
    """Valide un échantillon de communes pour compatibilité.

    Args:
        communes (pd.DataFrame): Table des communes.
        taille_echantillon (int): Nombre de lignes à tester.

    Returns:
        bool: True si la validation s'est exécutée.
    """
    del taille_echantillon
    valider_communes(communes)
    return True


__all__ = [
    "CommuneSchema",
    "valider_communes",
    "valider_echantillon_communes",
]
