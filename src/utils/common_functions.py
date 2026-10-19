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


def taux_par_tranche(communes: pd.DataFrame) -> pd.DataFrame:
    """Calcule le taux de morts de chaque taille de commune.

    Le taux est pondéré par la population (total des morts sur total des
    habitants) : il compare des groupes de Français, pas des moyennes de
    communes.
    """
    bornes = [minimum for minimum, _ in config.TRANCHES_POPULATION.values()]
    tranche = pd.cut(
        communes["pop_1911"],
        bins=[*bornes, float("inf")],
        right=False,
        labels=list(config.TRANCHES_POPULATION),
    )
    # observed=False garde les tranches vides, pour que l'axe ne change
    # pas quand un filtre retire toutes les grandes villes
    totaux = communes.groupby(tranche, observed=False).agg(
        communes=("pop_1911", "size"),
        habitants=("pop_1911", "sum"),
        morts=("morts", "sum"),
    )
    totaux["taux"] = (1000 * totaux["morts"] / totaux["habitants"]).fillna(0)
    return totaux.rename_axis("tranche").reset_index()
