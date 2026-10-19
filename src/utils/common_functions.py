"""Fonctions communes au dashboard."""

import pandas as pd
from sqlalchemy import create_engine

import config


def lire_table(nom: str, url: str = config.DB_URL) -> pd.DataFrame:
    """Lit une table de la base SQLite."""
    engine = create_engine(url)
    table = pd.read_sql(nom, engine)
    engine.dispose()
    return table


def filtrer_communes(
    communes: pd.DataFrame,
    departements: list[str],
    tranches: list[str],
    exclure_annexees: bool,
) -> pd.DataFrame:
    """Garde les communes qui correspondent aux filtres choisis.

    Une liste vide de départements ou de tranches signifie « aucun
    filtre » : on garde alors toutes les communes.
    """
    masque = pd.Series(True, index=communes.index)
    if departements:
        masque &= communes["departement"].isin(departements)
    if tranches:
        dans_une_tranche = pd.Series(False, index=communes.index)
        for tranche in tranches:
            minimum, maximum = config.TRANCHES_POPULATION[tranche]
            dans_une_tranche |= communes["pop_1911"].between(
                minimum, maximum, inclusive="left"
            )
        masque &= dans_une_tranche
    if exclure_annexees:
        # L'Alsace-Moselle était allemande en 1914 : ses soldats ont
        # surtout combattu dans l'armée allemande et sont absents de la base.
        masque &= ~communes["annexee_1914"]
    return communes[masque]
