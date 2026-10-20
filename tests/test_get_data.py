"""Tests de get_data."""

import zipfile
from pathlib import Path

from src.utils.get_data import extraire_csv, telecharger_fichier


def test_fichier_existant_non_retelecharge(tmp_path: Path) -> None:
    """Fichier existant."""
    fichier = tmp_path / "data.csv"
    fichier.write_text("a;b\n1;2\n", encoding="utf8")
    assert telecharger_fichier("http://adresse.invalide", fichier)
    assert fichier.read_text(encoding="utf8") == "a;b\n1;2\n"


def test_url_injoignable(tmp_path: Path) -> None:
    """URL injoignable."""
    destination = tmp_path / "absent.csv"
    assert not telecharger_fichier("http://adresse.invalide", destination)
    assert not destination.exists()


def test_extraction_sans_sous_dossier(tmp_path: Path) -> None:
    """Extraction sans sous-dossier."""
    chemin_zip = tmp_path / "archive.zip"
    with zipfile.ZipFile(chemin_zip, "w") as archive:
        archive.writestr("sous_dossier/fichier_a.csv", "x;y\n1;2\n")
        archive.writestr("sous_dossier/lisezmoi.txt", "ignoré")
    extraire_csv(chemin_zip, tmp_path)
    assert (tmp_path / "fichier_a.csv").exists()
    assert not (tmp_path / "lisezmoi.txt").exists()
