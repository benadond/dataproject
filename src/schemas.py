"""Schémas Pydantic pour la validation des données."""

import re
from time import perf_counter
from typing import Any

import pandas as pd
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
)

from src.utils.common_functions import afficher_etape, formater_duree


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


def valider_communes(communes: pd.DataFrame) -> tuple[int, int]:
    """Valide l'ensemble des communes avant leur insertion dans la base.

    Args:
        communes (pd.DataFrame): DataFrame complet des communes calculées.

    Returns:
        tuple[int, int]: Couple (lignes validées, lignes invalides).
    """
    debut = perf_counter()
    nb_valides = 0
    invalides: list[dict[str, Any]] = []
    for ligne in communes.to_dict(orient="records"):
        try:
            CommuneSchema.model_validate(ligne)
            nb_valides += 1
        except ValidationError as err:
            invalides.append({"ligne": ligne, "erreur": str(err)})

    duree = perf_counter() - debut
    duree_str = formater_duree(duree)
    afficher_etape(
        f"Validation Pydantic : {nb_valides} communes validées, "
        f"{len(invalides)} invalides en {duree_str} s"
    )
    if invalides:
        afficher_etape(f"Exemples de lignes invalides : {invalides[:10]}")
    return nb_valides, len(invalides)
