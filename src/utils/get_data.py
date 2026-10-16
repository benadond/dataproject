"""Téléchargement des données brutes dans data/raw/."""

import zipfile
from pathlib import Path

import requests

import config


def download_file(url: str, destination: Path) -> bool:
    """Télécharge un fichier s'il n'existe pas déjà."""
    if destination.exists():
        return True
    try:
        response = requests.get(
            url,
            headers={"User-Agent": config.USER_AGENT},
            timeout=config.TIMEOUT,
        )
    except requests.RequestException as error:
        print(f"Téléchargement impossible : {url} ({error})")
        return False
    if response.status_code != 200:
        print(f"Téléchargement impossible : {url} ({response.status_code})")
        return False
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(response.content)
    return True


def extract_csv_files(zip_path: Path, destination: Path) -> None:
    """Extrait les CSV d'une archive zip sans leur sous-dossier."""
    with zipfile.ZipFile(zip_path) as archive:
        for member in archive.namelist():
            if member.endswith(".csv"):
                target = destination / Path(member).name
                target.write_bytes(archive.read(member))


def download_archives(urls: list[str], destination: Path) -> None:
    """Télécharge, extrait puis supprime des archives zip."""
    destination.mkdir(parents=True, exist_ok=True)
    if any(destination.glob("*.csv")):
        return
    for number, url in enumerate(urls, start=1):
        zip_path = config.RAW_DIR / f"{destination.name}_{number}.zip"
        if download_file(url, zip_path):
            extract_csv_files(zip_path, destination)
            zip_path.unlink()


def get_data() -> None:
    """Télécharge les trois sources dans data/raw/."""
    download_archives(config.MPF_URLS, config.MPF_DIR)
    download_archives(config.ANNOTATIONS_URLS, config.ANNOTATIONS_DIR)
    download_file(config.CASSINI_URL, config.CASSINI_FILE)


if __name__ == "__main__":
    get_data()