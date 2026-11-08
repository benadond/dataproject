"""Téléchargement des données brutes dans data/raw/."""

import zipfile
from pathlib import Path
from time import perf_counter

import requests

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
    try:
        reponse = requests.get(
            url,
            headers={"User-Agent": config.USER_AGENT},
            timeout=config.TIMEOUT,
        )
    except requests.RequestException as erreur:
        afficher_etape(f"Téléchargement impossible : {url} ({erreur})")
        afficher_etape("Relancez quand la connexion est revenue")
        return False
    if reponse.status_code != 200:
        afficher_etape(
            f"Téléchargement impossible : {url} ({reponse.status_code})"
        )
        afficher_etape("Vérifiez l'adresse ou relancez ultérieurement")
        return False
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(reponse.content)
    return True


def extraire_csv(chemin_zip: Path, destination: Path) -> None:
    """Extrait les CSV d'une archive zip sans leur sous-dossier.

    Args:
        chemin_zip (Path): Chemin de l'archive zip à extraire.
        destination (Path): Dossier cible pour les fichiers CSV.

    Returns:
        None: Aucune valeur renvoyée.
    """
    with zipfile.ZipFile(chemin_zip) as archive:
        for nom in archive.namelist():
            if nom.endswith(".csv"):
                fichier = destination / Path(nom).name
                fichier.write_bytes(archive.read(nom))


def telecharger_archives(urls: list[str], destination: Path) -> None:
    """Télécharge, extrait puis supprime des archives zip.

    Args:
        urls (list[str]): Liste des adresses des archives à récupérer.
        destination (Path): Dossier cible où extraire les données.

    Returns:
        None: Aucune valeur renvoyée.
    """
    destination.mkdir(parents=True, exist_ok=True)
    if any(destination.glob("*.csv")):
        afficher_etape(f"Déjà présent : {destination.name}")
        return
    for numero, url in enumerate(urls, start=1):
        chemin_zip = config.RAW_DIR / f"{destination.name}_{numero}.zip"
        if telecharger_fichier(url, chemin_zip):
            afficher_etape(f"Extraction : {chemin_zip.name}")
            extraire_csv(chemin_zip, destination)
            chemin_zip.unlink()


def get_data() -> None:
    """Télécharge les sources dans data/raw/.

    Returns:
        None: Aucune valeur renvoyée.
    """
    debut = perf_counter()
    telecharger_archives(config.MPF_URLS, config.MPF_DIR)
    telecharger_archives(config.ANNOTATIONS_URLS, config.ANNOTATIONS_DIR)
    telecharger_fichier(config.CASSINI_URL, config.CASSINI_FILE)
    telecharger_archives(config.INSEE_URLS, config.INSEE_DIR)
    telecharger_fichier(config.CONTOURS_URL, config.CONTOURS_FILE)
    telecharger_fichier(
        config.CONTOURS_DEPARTEMENTS_URL, config.CONTOURS_DEPARTEMENTS_FILE
    )
    duree = perf_counter() - debut
    afficher_etape(f"Téléchargement terminé en {formater_duree(duree)} s")


if __name__ == "__main__":
    get_data()
