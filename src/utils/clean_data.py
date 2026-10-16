"""Nettoyage des données brutes et remplissage de la base SQLite."""

from pathlib import Path

import pandas as pd

import config


def lire_dossier_mpf(dossier: Path, colonnes: list[str]) -> pd.DataFrame:
    """Lit tous les CSV d'un dossier en texte."""
    return pd.concat(
        [
            pd.read_csv(
                chemin,
                sep=config.MPF_SEPARATOR,
                usecols=colonnes,
                dtype=pd.StringDtype(),
            )
            for chemin in sorted(dossier.glob("*.csv"))
        ],
        ignore_index=True,
    )


def filtrer_soldats(soldats: pd.DataFrame) -> pd.DataFrame:
    """Garde les Morts pour la France nés en France métropolitaine."""
    departement = soldats["id_naissance_departement_intitule"].fillna("")
    masque = (
        (soldats["id_mention_intitule"] == "Mort pour la France")
        & (soldats["id_naissance_pays_intitule"] == "France")
        & ~departement.str.startswith("97")
        & ~departement.str.startswith("98")
    )
    return soldats[masque].reset_index(drop=True)


def commune_par_fiche(annotations: pd.DataFrame) -> pd.Series:
    """Donne, pour chaque fiche, la commune la plus souvent saisie."""
    comptage = annotations.value_counts(
        ["lien_ark_fiche", "id_naissance_lieu_intitule"]
    ).reset_index()
    comptage = comptage.drop_duplicates("lien_ark_fiche")
    return comptage.set_index("lien_ark_fiche")["id_naissance_lieu_intitule"]


def completer_communes(
    soldats: pd.DataFrame, annotations: pd.DataFrame
) -> pd.DataFrame:
    """Remplit les communes de naissance vides avec les annotations."""
    communes = soldats["lien_ark_fiche"].map(commune_par_fiche(annotations))
    soldats = soldats.copy()
    soldats["id_naissance_lieu_intitule"] = soldats[
        "id_naissance_lieu_intitule"
    ].fillna(communes)
    return soldats


def normaliser_noms(noms: pd.Series) -> pd.Series:
    """Met les noms de communes sous une forme simple pour les comparer."""
    noms = noms.str.replace(r"^(.*) \((Le|La|Les|L')\)$", r"\2 \1", regex=True)
    noms = noms.str.replace(r" \(.*\)", "", regex=True)
    noms = noms.str.replace(r" \d+(er|e) arrondissement$", "", regex=True)
    noms = noms.str.lower().str.normalize("NFKD")
    noms = noms.str.encode("ascii", errors="ignore").str.decode("ascii")
    noms = noms.str.replace("-", " ").str.replace("'", " ")
    noms = noms.str.replace(r"^st ", "saint ", regex=True)
    noms = noms.str.replace(r"^ste ", "sainte ", regex=True)
    return noms.str.split().str.join(" ")


def code_departement(departements: pd.Series) -> pd.Series:
    """Extrait le code du département, sans zéro devant."""
    parties = departements.str.split(" - ")
    code = parties.str[0].where(parties.str[0] != "20", parties.str[1])
    return code.str.lstrip("0")


def ajouter_cles(soldats: pd.DataFrame) -> pd.DataFrame:
    """Ajoute le nom de commune normalisé et le code du département."""
    soldats = soldats.copy()
    soldats["commune"] = normaliser_noms(soldats["id_naissance_lieu_intitule"])
    soldats["departement"] = code_departement(
        soldats["id_naissance_departement_intitule"]
    )
    return soldats