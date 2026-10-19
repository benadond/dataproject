"""Configuration du projet."""

from pathlib import Path

ROOT_DIR: Path = Path(__file__).resolve().parent
DATA_DIR: Path = ROOT_DIR / "data"
RAW_DIR: Path = DATA_DIR / "raw"
DB_PATH: Path = DATA_DIR / "db.sqlite"
DB_URL: str = f"sqlite:///{DB_PATH}"

TABLE_RAW: str = "raw"
TABLE_RAW_ANNOTATIONS: str = "raw_annotations"
TABLE_RAW_COMMUNES: str = "raw_communes"
TABLE_CLEANED: str = "cleaned"

USER_AGENT: str = (
    "Mozilla/5.0 (X11; Linux x86_64; rv:130.0) Gecko/20100101 Firefox/130.0"
)
TIMEOUT: int = 300

MPF_SEPARATOR: str = ";"
MPF_DOWNLOAD_URL: str = (
    "https://www.memoiredeshommes.defense.gouv.fr"
    "/_recherche-images/download/38333/fichier/{file_id}/0"
)

MPF_DIR: Path = RAW_DIR / "mpf" / "BaseBrute"
MPF_URLS: list[str] = [
    MPF_DOWNLOAD_URL.format(file_id=file_id) for file_id in (1461, 1462)
]
MPF_COLUMNS: list[str] = [
    "lien_ark_fiche",
    "id_mention_intitule",
    "naissance_jour_mois_annee",
    "id_naissance_lieu_intitule",
    "id_naissance_departement_intitule",
    "id_naissance_pays_intitule",
    "deces_jour_mois_annee",
    "id_deces_departement_intitule",
    "id_deces_pays_intitule",
    "id_grade_intitule",
    "id_unite_intitule",
]

ANNOTATIONS_DIR: Path = RAW_DIR / "mpf" / "Annotations"
ANNOTATIONS_URLS: list[str] = [
    MPF_DOWNLOAD_URL.format(file_id=file_id) for file_id in (1463, 1464)
]
COLONNES_A_COMPLETER: list[str] = [
    "naissance_jour_mois_annee",
    "id_naissance_lieu_intitule",
    "deces_jour_mois_annee",
    "id_deces_departement_intitule",
    "id_deces_pays_intitule",
    "id_grade_intitule",
]
ANNOTATIONS_COLUMNS: list[str] = ["lien_ark_fiche", *COLONNES_A_COMPLETER]
DATE_INCONNUE: str = "0000-00-00"

CASSINI_URL: str = "https://didomena.ehess.fr/downloads/kd17cw827"
CASSINI_FILE: Path = RAW_DIR / "lieux_cassini_devenus_communes.csv"
CASSINI_COLUMNS: list[str] = [
    "noacass",
    "nom_cassini",
    "nom_an3",
    "nom_1801",
    "nom_1999",
    "departement_1999",
    "commune_mars_2021",
    "pop_1911_info",
    "pop_1911_val",
    "position_1999",
    "position_cassini",
]

HOST: str = "127.0.0.1"
PORT: int = 8050
DEBUG: bool = False

AGE_MIN: int = 15
AGE_MAX: int = 60
TABLE_COMMUNES: str = "communes"
ALSACE_MOSELLE: list[str] = ["57", "67", "68"]
POP_MIN: int = 50