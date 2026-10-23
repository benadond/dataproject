"""Fonctions communes au dashboard."""

import gzip
import json
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine

import config


def lire_table(nom: str, url: str = config.DB_URL) -> pd.DataFrame:
    """Lit une table de la base SQLite."""
    engine = create_engine(url)
    table = pd.read_sql(nom, engine)
    engine.dispose()
    return table


def lire_contours(chemin: Path = config.CONTOURS_FILE) -> dict[str, dict]:
    """Lit les contours des communes, rangés par code INSEE."""
    with gzip.open(chemin, "rt", encoding="utf8") as fichier:
        geojson = json.load(fichier)
    return {
        commune["properties"]["code"]: commune["geometry"]
        for commune in geojson["features"]
    }


def filtrer_communes(
    communes: pd.DataFrame,
    departements: list[str],
    tranches: list[str],
    exclure_annexees: bool,
) -> pd.DataFrame:
    """Garde les communes qui correspondent aux filtres choisis.

    Une liste vide de départements signifie « toute la France ». Les
    tranches, elles, sont toutes cochées au départ : n'en cocher aucune
    ne garde aucune commune.
    """
    masque = pd.Series(True, index=communes.index)
    if departements:
        masque &= communes["departement"].isin(departements)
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


def filtrer_morts(
    soldats: pd.DataFrame, communes: pd.DataFrame
) -> pd.DataFrame:
    """Garde les soldats nés dans les communes affichées.

    Les soldats suivent ainsi tous les filtres des communes, et leur
    nombre est celui du résumé.
    """
    return soldats[soldats["code_insee"].isin(communes["code_insee"])]


def taux_global(communes: pd.DataFrame) -> float:
    """Calcule le taux de morts pour 1 000 habitants d'un groupe de communes.

    Taux pondéré par la population, et non moyenne des taux : sinon un
    hameau de 50 habitants pèserait autant que Paris.
    """
    population = communes["pop_1911"].sum()
    if not population:
        return 0.0
    return float(1000 * communes["morts"].sum() / population)


def morts_par_annee(soldats: pd.DataFrame) -> pd.DataFrame:
    """Compte les morts de chaque année de la guerre, même sans mort."""
    annees = range(config.ANNEE_DEBUT, config.ANNEE_FIN + 1)
    comptage = soldats["annee_deces"].value_counts()
    comptage = comptage.reindex(annees, fill_value=0)
    return pd.DataFrame({"annee": list(annees), "morts": comptage.to_numpy()})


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
