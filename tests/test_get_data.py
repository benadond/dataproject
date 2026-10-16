"""Tests de get_data."""

import zipfile
from pathlib import Path

from src.utils.get_data import download_file, extract_csv_files


def test_download_file_skips_existing_file(tmp_path: Path) -> None:
    """Fichier existant."""
    existing = tmp_path / "data.csv"
    existing.write_text("a;b\n1;2\n", encoding="utf8")
    assert download_file("http://adresse.invalide", existing)
    assert existing.read_text(encoding="utf8") == "a;b\n1;2\n"


def test_download_file_handles_network_error(tmp_path: Path) -> None:
    """URL injoignable."""
    destination = tmp_path / "absent.csv"
    assert not download_file("http://adresse.invalide", destination)
    assert not destination.exists()


def test_extract_csv_files_flattens_subfolder(tmp_path: Path) -> None:
    """Extraction sans sous-dossier."""
    zip_path = tmp_path / "archive.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.writestr("sous_dossier/fichier_a.csv", "x;y\n1;2\n")
        archive.writestr("sous_dossier/lisezmoi.txt", "ignoré")
    extract_csv_files(zip_path, tmp_path)
    assert (tmp_path / "fichier_a.csv").exists()
    assert not (tmp_path / "lisezmoi.txt").exists()