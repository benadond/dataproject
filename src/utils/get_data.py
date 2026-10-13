"""Téléchargement des données brutes et remplissage des tables raw."""

import zipfile
from pathlib import Path

import pandas as pd
import requests
from sqlalchemy import create_engine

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
        response.raise_for_status()
    except requests.RequestException as error:
        print(f"Téléchargement impossible : {url} ({error})")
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


def read_mpf_folder(folder: Path, columns: list[str]) -> pd.DataFrame:
    """Lit tous les CSV d'un dossier en texte."""
    return pd.concat(
        [
            pd.read_csv(
                path,
                sep=config.MPF_SEPARATOR,
                usecols=columns,
                dtype=pd.StringDtype(),
            )
            for path in sorted(folder.glob("*.csv"))
        ],
        ignore_index=True,
    )


def read_cassini_file(csv_path: Path, columns: list[str]) -> pd.DataFrame:
    """Lit la base Cassini en texte."""
    return pd.read_csv(csv_path, usecols=columns, dtype=pd.StringDtype())


def save_table(dataframe: pd.DataFrame, table: str) -> None:
    """Écrit une DataFrame dans la base SQLite."""
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    engine = create_engine(config.DB_URL)
    with engine.begin() as connection:
        dataframe.to_sql(table, connection, if_exists="replace", index=False)
    engine.dispose()


def get_data() -> None:
    """Télécharge les sources et remplit les tables brutes."""
    download_archives(config.MPF_URLS, config.MPF_DIR)
    download_archives(config.ANNOTATIONS_URLS, config.ANNOTATIONS_DIR)
    download_file(config.CASSINI_URL, config.CASSINI_FILE)

    save_table(
        read_mpf_folder(config.MPF_DIR, config.MPF_COLUMNS),
        config.TABLE_RAW,
    )
    save_table(
        read_mpf_folder(config.ANNOTATIONS_DIR, config.ANNOTATIONS_COLUMNS),
        config.TABLE_RAW_ANNOTATIONS,
    )
    save_table(
        read_cassini_file(config.CASSINI_FILE, config.CASSINI_COLUMNS),
        config.TABLE_RAW_COMMUNES,
    )


if __name__ == "__main__":
    get_data()