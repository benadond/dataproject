"""Téléchargement des données brutes dans data/raw/."""

import zipfile
from pathlib import Path

import requests

import config


def telecharger_fichier(url: str, destination: Path) -> bool:
    """Télécharge un fichier s'il n'existe pas déjà."""
    if destination.exists():
        return True
    try:
        reponse = requests.get(
            url,
            headers={"User-Agent": config.USER_AGENT},
            timeout=config.TIMEOUT,
        )
    except requests.RequestException as erreur:
        print(f"Téléchargement impossible : {url} ({erreur})")
        return False
    if reponse.status_code != 200:
        print(f"Téléchargement impossible : {url} ({reponse.status_code})")
        return False
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(reponse.content)
    return True


def extraire_csv(chemin_zip: Path, destination: Path) -> None:
    """Extrait les CSV d'une archive zip sans leur sous-dossier."""
    with zipfile.ZipFile(chemin_zip) as archive:
        for nom in archive.namelist():
            if nom.endswith(".csv"):
                fichier = destination / Path(nom).name
                fichier.write_bytes(archive.read(nom))


def telecharger_archives(urls: list[str], destination: Path) -> None:
    """Télécharge, extrait puis supprime des archives zip."""
    destination.mkdir(parents=True, exist_ok=True)
    if any(destination.glob("*.csv")):
        return
    for numero, url in enumerate(urls, start=1):
        chemin_zip = config.RAW_DIR / f"{destination.name}_{numero}.zip"
        if telecharger_fichier(url, chemin_zip):
            extraire_csv(chemin_zip, destination)
            chemin_zip.unlink()


def get_data() -> None:
    """Télécharge les sources dans data/raw/."""
    telecharger_archives(config.MPF_URLS, config.MPF_DIR)
    telecharger_archives(config.ANNOTATIONS_URLS, config.ANNOTATIONS_DIR)
    telecharger_fichier(config.CASSINI_URL, config.CASSINI_FILE)
    telecharger_archives(config.INSEE_URLS, config.INSEE_DIR)
    telecharger_fichier(config.CONTOURS_URL, config.CONTOURS_FILE)
    telecharger_fichier(
        config.CONTOURS_DEPARTEMENTS_URL, config.CONTOURS_DEPARTEMENTS_FILE
    )

if __name__ == "__main__":
    get_data()
