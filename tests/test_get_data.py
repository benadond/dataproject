"""Tests de src/utils/get_data.py."""

import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest
import requests

from src.utils.get_data import (
    extraire_csv,
    telecharger_archives,
    telecharger_fichier,
)


def requete_impossible(*_args: object, **_kwargs: object) -> None:
    """Simule une requête qui échoue faute de réseau.

    Returns:
        None: Lève toujours une exception ConnectionError.
    """
    raise requests.ConnectionError("réseau absent")


def reponse_introuvable(*_args: object, **_kwargs: object) -> SimpleNamespace:
    """Simule une réponse 404.

    Returns:
        SimpleNamespace: Objet réponse factice avec code HTTP 404.
    """
    return SimpleNamespace(status_code=404, content=b"")


def test_fichier_existant_non_retelecharge(tmp_path: Path) -> None:
    """Un fichier déjà présent n'est pas retéléchargé.

    Args:
        tmp_path (Path): Répertoire temporaire de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    fichier = tmp_path / "donnees.csv"
    fichier.write_text("a;b\n1;2\n", encoding="utf8")
    assert telecharger_fichier("http://adresse.invalide", fichier)
    assert fichier.read_text(encoding="utf8") == "a;b\n1;2\n"


def test_url_injoignable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Une URL injoignable ne crée aucun fichier.

    Args:
        tmp_path (Path): Répertoire temporaire de test.
        monkeypatch (pytest.MonkeyPatch): Outil de substitution pytest.

    Returns:
        None: Aucune valeur renvoyée.
    """
    monkeypatch.setattr(requests, "get", requete_impossible)
    destination = tmp_path / "absent.csv"
    assert not telecharger_fichier("http://adresse.invalide", destination)
    assert not destination.exists()


def test_fichier_introuvable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Une réponse 404 ne crée aucun fichier.

    Args:
        tmp_path (Path): Répertoire temporaire de test.
        monkeypatch (pytest.MonkeyPatch): Outil de substitution pytest.

    Returns:
        None: Aucune valeur renvoyée.
    """
    monkeypatch.setattr(requests, "get", reponse_introuvable)
    destination = tmp_path / "absent.csv"
    assert not telecharger_fichier("http://adresse.invalide", destination)
    assert not destination.exists()


def test_extraction_sans_sous_dossier(tmp_path: Path) -> None:
    """Les CSV d'un sous-dossier du zip sont extraits à plat.

    Args:
        tmp_path (Path): Répertoire temporaire de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    chemin_zip = tmp_path / "archive.zip"
    with zipfile.ZipFile(chemin_zip, "w") as archive:
        archive.writestr("sous_dossier/fichier_a.csv", "x;y\n1;2\n")
        archive.writestr("sous_dossier/lisezmoi.txt", "ignoré")
    assert extraire_csv(chemin_zip, tmp_path)
    assert (tmp_path / "fichier_a.csv").exists()
    assert not (tmp_path / "lisezmoi.txt").exists()


def test_extraire_csv_archive_corrompue(tmp_path: Path) -> None:
    """Une archive invalide ne lève pas d'exception et renvoie False.

    Args:
        tmp_path (Path): Répertoire temporaire de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    fichier_corrompu = tmp_path / "corrompu.zip"
    fichier_corrompu.write_bytes(b"contenu non-zip")
    assert not extraire_csv(fichier_corrompu, tmp_path)


def test_archive_manquante_retelechargee(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Une archive manquante est retéléchargée lors d'une relance.

    Args:
        tmp_path (Path): Répertoire temporaire de test.
        monkeypatch (pytest.MonkeyPatch): Outil de substitution pytest.

    Returns:
        None: Aucune valeur renvoyée.
    """
    destination = tmp_path / "sources"
    destination.mkdir()
    # Archive 1 déjà téléchargée et marquée
    (destination / ".archive_1.ok").touch()
    (destination / "fichier_1.csv").write_text("a;b\n1;2\n", encoding="utf8")

    appels_telechargement: list[str] = []

    def simuler_telechargement(url: str, chemin_zip: Path) -> bool:
        """Simule le téléchargement d'un zip.

        Args:
            url (str): URL source.
            chemin_zip (Path): Chemin de destination.

        Returns:
            bool: Toujours True.
        """
        appels_telechargement.append(url)
        chemin_zip.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(chemin_zip, "w") as archive:
            archive.writestr("fichier_2.csv", "a;b\n3;4\n")
        return True

    monkeypatch.setattr(
        "src.utils.get_data.telecharger_fichier", simuler_telechargement
    )

    urls = ["http://fake/1.zip", "http://fake/2.zip"]
    assert telecharger_archives(urls, destination)
    # Seule l'archive 2 manquante a été téléchargée
    assert appels_telechargement == ["http://fake/2.zip"]
    assert (destination / "fichier_2.csv").exists()
    assert (destination / ".complet").exists()
