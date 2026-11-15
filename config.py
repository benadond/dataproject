"""Configuration du projet."""

from pathlib import Path

ROOT_DIR: Path = Path(__file__).resolve().parent
DATA_DIR: Path = ROOT_DIR / "data"
RAW_DIR: Path = DATA_DIR / "raw"
DB_PATH: Path = DATA_DIR / "db.sqlite"
DB_URL: str = f"sqlite:///{DB_PATH}"

TABLE_CLEANED: str = "cleaned"
TABLE_COMMUNES: str = "communes"
TABLE_RAW_MPF: str = "raw_mpf"
TABLE_RAW_ANNOTATIONS: str = "raw_annotations"
TABLE_RAW_CASSINI: str = "raw_cassini"
TABLE_RAW_INSEE_COMMUNES: str = "raw_insee_communes"
TABLE_RAW_INSEE_MOUVEMENTS: str = "raw_insee_mouvements"
TABLES_RAW: list[str] = [
    TABLE_RAW_MPF,
    TABLE_RAW_ANNOTATIONS,
    TABLE_RAW_CASSINI,
    TABLE_RAW_INSEE_COMMUNES,
    TABLE_RAW_INSEE_MOUVEMENTS,
]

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
    "pop_1906_val",
    "pop_1911_val",
    "pop_1921_val",
    "position_1999",
    "position_cassini",
]

INSEE_DIR: Path = RAW_DIR / "insee"
INSEE_URL: str = "https://www.insee.fr/fr/statistiques/fichier/5057840/"
INSEE_URLS: list[str] = [
    INSEE_URL + "commune2021-csv.zip",
    INSEE_URL + "mvtcommune2021-csv.zip",
]
INSEE_COMMUNES: Path = INSEE_DIR / "commune2021.csv"
INSEE_MOUVEMENTS: Path = INSEE_DIR / "mvtcommune2021.csv"

# Contours des communes de 2021, simplifiés à 1 km pour garder une carte légère
CONTOURS_URL: str = (
    "https://etalab-datasets.geo.data.gouv.fr/contours-administratifs"
    "/2021/geojson/communes-1000m.geojson.gz"
)
CONTOURS_FILE: Path = RAW_DIR / "communes-1000m.geojson.gz"

CONTOURS_DEPARTEMENTS_URL: str = (
    "https://etalab-datasets.geo.data.gouv.fr/contours-administratifs"
    "/2021/geojson/departements-1000m.geojson.gz"
)
CONTOURS_DEPARTEMENTS_FILE: Path = RAW_DIR / "departements-1000m.geojson.gz"

AGE_MIN: int = 15
AGE_MAX: int = 60
ANNEE_DEBUT: int = 1914
ANNEE_FIN: int = 1919
# La carte animée commence à l'entrée en guerre, en août 1914
MOIS_DEBUT: int = 8
ALSACE_MOSELLE: list[str] = ["57", "67", "68"]
ANCIENS_DEPARTEMENTS: dict[str, list[str]] = {
    "68": ["90"],
    "75": ["92", "93", "94"],
    "78": ["91", "92", "93", "94", "95"],
    "38": ["69"],
}
POP_MIN: int = 50

# Tailles de commune en 1911 : (minimum inclus, maximum exclu)
TRANCHES_POPULATION: dict[str, tuple[float, float]] = {
    "Moins de 500 hab.": (0, 500),
    "500 à 2 000 hab.": (500, 2_000),
    "2 000 à 10 000 hab.": (2_000, 10_000),
    "Plus de 10 000 hab.": (10_000, float("inf")),
}

# Nombre de cartes conservées en mémoire pour les filtres fréquents
CACHE_MAXSIZE_CARTES: int = 32

HOST: str = "127.0.0.1"
PORT: int = 8050
DEBUG: bool = False
