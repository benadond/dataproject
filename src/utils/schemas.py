"""Schémas Pydantic pour la validation des données."""

import re

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, field_validator


class CommuneSchema(BaseModel):
    """Schéma de validation d'une commune selon les critères métier."""

    model_config = ConfigDict(strict=False, from_attributes=True)

    code_insee: str = Field(..., description="Code INSEE sur 5 caractères")
    nom: str = Field(
        ..., min_length=1, description="Nom officiel de la commune"
    )
    departement: str = Field(..., min_length=1, description="Code département")
    pop_1911: int = Field(
        gt=0, description="Population 1911 strictement positive"
    )
    morts: int = Field(ge=0, description="Nombre de morts positif ou nul")
    taux: float = Field(
        ge=0.0, description="Taux de mortalité pour 1 000 hab."
    )
    lat: float = Field(
        ge=-90.0, le=90.0, description="Latitude géographique valide"
    )
    lon: float = Field(
        ge=-180.0, le=180.0, description="Longitude géographique valide"
    )
    annexee_1914: int = Field(
        ge=0, le=1, description="Indicateur d'annexion en 1914 (0 ou 1)"
    )

    @field_validator("code_insee")
    @classmethod
    def valider_code_insee(cls, valeur: str) -> str:
        """Vérifie le format du code INSEE (5 chiffres ou Corse 2A/2B).

        Args:
            valeur (str): Code INSEE à vérifier.

        Returns:
            str: Code INSEE validé.

        Raises:
            ValueError: Si le format ne correspond pas à un code valide.
        """
        motif = r"^(?:[0-9]{5}|2[AB][0-9]{3})$"
        if not re.match(motif, valeur):
            raise ValueError(f"Code INSEE invalide : {valeur}")
        return valeur


def valider_echantillon_communes(
    communes: pd.DataFrame, taille_echantillon: int = 100
) -> bool:
    """Valide un échantillon de communes avec le schéma Pydantic.

    Args:
        communes (pd.DataFrame): DataFrame des communes.
        taille_echantillon (int): Nombre de lignes à tester (100 par défaut).

    Returns:
        bool: Vrai si toutes les lignes échantillonnées sont valides.
    """
    if communes.empty:
        return True
    echantillon = communes.head(taille_echantillon)
    lignes = echantillon.to_dict(orient="records")
    for ligne in lignes:
        CommuneSchema.model_validate(dict(ligne))
    return True
