"""Téléchargement des données brutes dans data/raw/."""

import zipfile
from pathlib import Path
from time import perf_counter
from typing import Literal

import pandas as pd
import requests
from sqlalchemy import create_engine

import config
from src.utils.common_functions import afficher_etape, formater_duree


def telecharger_fichier(url: str, destination: Path) -> bool:
    """Télécharge un fichier s'il n'existe pas déjà.

    Args:
        url (str): Adresse distante du fichier à télécharger.
        destination (Path): Chemin local de sauvegarde.

    Returns:
        bool: Vrai si le fichier est présent ou téléchargé avec succès.
    """
    if destination.exists():
        afficher_etape(f"Déjà présent : {destination.name}")
        return True
    afficher_etape(f"Téléchargement : {destination.name}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    fichier_temporaire = destination.with_suffix(destination.suffix + ".part")
    try:
        reponse = requests.get(
            url,
            headers={"User-Agent": config.USER_AGENT},
            timeout=config.TIMEOUT,
        )
    except requests.RequestException as erreur:
        afficher_etape(f"Téléchargement impossible : {url} ({erreur})")
        afficher_etape("Connexion internet nécessaire au premier lancement")
        return False
    if reponse.status_code != 200:
        afficher_etape(
            f"Téléchargement impossible : {url} ({reponse.status_code})"
        )
        afficher_etape("Connexion internet nécessaire au premier lancement")
        return False
    try:
        fichier_temporaire.write_bytes(reponse.content)
        fichier_temporaire.rename(destination)
    except OSError as erreur:
        afficher_etape(f"Écriture impossible : {destination.name} ({erreur})")
        return False
    return True


def extraire_csv(chemin_zip: Path, destination: Path) -> bool:
    """Extrait les CSV d'une archive zip sans leur sous-dossier.

    Args:
        chemin_zip (Path): Chemin de l'archive zip à extraire.
        destination (Path): Dossier cible pour les fichiers CSV.

    Returns:
        bool: Vrai si l'extraction a réussi.
    """
    try:
        with zipfile.ZipFile(chemin_zip) as archive:
            for nom in archive.namelist():
                if nom.endswith(".csv"):
                    fichier = destination / Path(nom).name
                    fichier.write_bytes(archive.read(nom))
    except (zipfile.BadZipFile, OSError) as erreur:
        afficher_etape(f"Extraction impossible : {chemin_zip.name} ({erreur})")
        return False
    return True


def _verifier_dossier_deja_complet(
    destination: Path, temoin: Path
) -> bool:
    """Vérifie si les données d'un dossier sont déjà présentes.

    Args:
        destination (Path): Dossier cible.
        temoin (Path): Fichier témoin de complétion.

    Returns:
        bool: True si les données sont déjà présentes.
    """
    if temoin.exists():
        afficher_etape(f"Déjà présent : {destination.name}")
        return True

    nb_csv = len(list(destination.glob("*.csv")))
    deja_ok = (
        destination.name in ("BaseBrute", "Annotations") and nb_csv >= 26
    ) or (destination.name == "insee" and nb_csv >= 2)

    if deja_ok:
        temoin.touch()
        afficher_etape(f"Déjà présent : {destination.name}")
        return True
    return False


def _traiter_une_archive(
    url: str, destination: Path, numero: int
) -> bool:
    """Télécharge, extrait et supprime une archive individuelle.

    Args:
        url (str): Adresse de téléchargement de l'archive.
        destination (Path): Dossier de destination des fichiers extraits.
        numero (int): Numéro d'ordre de l'archive.

    Returns:
        bool: True si l'archive a été traitée avec succès.
    """
    chemin_zip = config.RAW_DIR / f"{destination.name}_{numero}.zip"
    temoin_archive = destination / f".archive_{numero}.ok"
    if temoin_archive.exists():
        return True
    if not telecharger_fichier(url, chemin_zip):
        return False
    afficher_etape(f"Extraction : {chemin_zip.name}")
    if not extraire_csv(chemin_zip, destination):
        return False
    temoin_archive.touch()
    try:
        chemin_zip.unlink()
    except OSError:
        pass
    return True


def telecharger_archives(urls: list[str], destination: Path) -> bool:
    """Télécharge, extrait puis supprime des archives zip.

    Args:
        urls (list[str]): Liste des adresses des archives à récupérer.
        destination (Path): Dossier cible où extraire les données.

    Returns:
        bool: Vrai si toutes les archives ont été récupérées et extraites.
    """
    destination.mkdir(parents=True, exist_ok=True)
    temoin = destination / ".complet"
    if _verifier_dossier_deja_complet(destination, temoin):
        return True

    for numero, url in enumerate(urls, start=1):
        if not _traiter_une_archive(url, destination, numero):
            return False

    temoin.touch()
    return True


def enregistrer_tables_brutes(url: str = config.DB_URL) -> None:
    """Enregistre les données brutes dans les tables raw de la base SQLite.

    Args:
        url (str): Adresse de connexion SQLAlchemy vers la base.

    Returns:
        None: Aucune valeur renvoyée.
    """
    afficher_etape("Écriture des tables brutes (raw) dans la base SQLite")
    try:
        engine = create_engine(url)
        with engine.begin() as conn:
            if config.CASSINI_FILE.exists():
                df_cassini = pd.read_csv(
                    config.CASSINI_FILE,
                    usecols=config.CASSINI_COLUMNS,
                    dtype=pd.StringDtype(),
                )
                df_cassini.to_sql(
                    config.TABLE_RAW_CASSINI,
                    conn,
                    if_exists="replace",
                    index=False,
                )
            if config.INSEE_COMMUNES.exists():
                df_insee_com = pd.read_csv(
                    config.INSEE_COMMUNES,
                    dtype=pd.StringDtype(),
                )
                df_insee_com.to_sql(
                    config.TABLE_RAW_INSEE_COMMUNES,
                    conn,
                    if_exists="replace",
                    index=False,
                )
            if config.INSEE_MOUVEMENTS.exists():
                df_insee_mvt = pd.read_csv(
                    config.INSEE_MOUVEMENTS,
                    dtype=pd.StringDtype(),
                )
                df_insee_mvt.to_sql(
                    config.TABLE_RAW_INSEE_MOUVEMENTS,
                    conn,
                    if_exists="replace",
                    index=False,
                )
            fichiers_mpf = sorted(config.MPF_DIR.glob("*.csv"))
            for i, chemin in enumerate(fichiers_mpf):
                mode_mpf: Literal["replace", "append"] = (
                    "replace" if i == 0 else "append"
                )
                df_mpf = pd.read_csv(
                    chemin,
                    sep=config.MPF_SEPARATOR,
                    usecols=config.MPF_COLUMNS,
                    dtype=pd.StringDtype(),
                )
                df_mpf.to_sql(
                    config.TABLE_RAW_MPF,
                    conn,
                    if_exists=mode_mpf,
                    index=False,
                )
            fichiers_ann = sorted(config.ANNOTATIONS_DIR.glob("*.csv"))
            for i, chemin in enumerate(fichiers_ann):
                mode_ann: Literal["replace", "append"] = (
                    "replace" if i == 0 else "append"
                )
                df_ann = pd.read_csv(
                    chemin,
                    sep=config.MPF_SEPARATOR,
                    usecols=config.ANNOTATIONS_COLUMNS,
                    dtype=pd.StringDtype(),
                )
                df_ann.to_sql(
                    config.TABLE_RAW_ANNOTATIONS,
                    conn,
                    if_exists=mode_ann,
                    index=False,
                )
        engine.dispose()
    except Exception as erreur:
        afficher_etape(
            f"Erreur lors de l'enregistrement des tables brutes : {erreur}"
        )
        raise


def get_data() -> bool:
    """Télécharge les sources dans data/raw/.

    Returns:
        bool: Vrai si tous les téléchargements ont réussi.
    """
    debut = perf_counter()
    etapes = [
        telecharger_archives(config.MPF_URLS, config.MPF_DIR),
        telecharger_archives(config.ANNOTATIONS_URLS, config.ANNOTATIONS_DIR),
        telecharger_fichier(config.CASSINI_URL, config.CASSINI_FILE),
        telecharger_archives(config.INSEE_URLS, config.INSEE_DIR),
        telecharger_fichier(config.CONTOURS_URL, config.CONTOURS_FILE),
        telecharger_fichier(
            config.CONTOURS_DEPARTEMENTS_URL, config.CONTOURS_DEPARTEMENTS_FILE
        ),
    ]
    if not all(etapes):
        afficher_etape(
            "Téléchargement incomplet : connexion internet nécessaire au "
            "premier lancement"
        )
        return False
    enregistrer_tables_brutes()
    duree = perf_counter() - debut
    afficher_etape(f"Téléchargement terminé en {formater_duree(duree)} s")
    return True


if __name__ == "__main__":
    get_data()
