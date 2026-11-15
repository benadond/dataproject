"""Tests pour les modèles SQLAlchemy et les schémas Pydantic."""

from pathlib import Path

import pandas as pd
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from src.models import (
    Base,
    Commune,
    compter_communes,
    creer_session,
    lire_commune,
)
from src.schemas import CommuneSchema, valider_communes


def test_modele_sqlalchemy_representation() -> None:
    """La méthode __repr__ affiche le code et le nom de la commune.

    Returns:
        None: Aucune valeur renvoyée.
    """
    commune = Commune(
        code_insee="50129",
        nom="Cherbourg",
        departement="50",
        pop_1911=43731,
        morts=1200,
        taux=27.4,
        lat=49.64,
        lon=-1.62,
        annexee_1914=0,
    )
    assert repr(commune) == "<Commune(code_insee='50129', nom='Cherbourg')>"


def test_modele_sqlalchemy_session_et_requetes(tmp_path: Path) -> None:
    """Vérifie la création, l'insertion et la requête ORM de communes.

    Args:
        tmp_path (Path): Répertoire temporaire de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    db_file = tmp_path / "test_orm.sqlite"
    url = f"sqlite:///{db_file}"
    engine = create_engine(url)
    Base.metadata.create_all(engine)

    session = creer_session(url)
    c1 = Commune(
        code_insee="50129",
        nom="Cherbourg",
        departement="50",
        pop_1911=43731,
        morts=1200,
        taux=27.4,
        lat=49.64,
        lon=-1.62,
        annexee_1914=0,
    )
    c2 = Commune(
        code_insee="75056",
        nom="Paris",
        departement="75",
        pop_1911=2888110,
        morts=70000,
        taux=24.2,
        lat=48.85,
        lon=2.35,
        annexee_1914=0,
    )
    session.add_all([c1, c2])
    session.commit()

    assert compter_communes(session=session) == 2
    trouvee = lire_commune("50129", session=session)
    assert trouvee is not None
    assert trouvee.nom == "Cherbourg"

    absente = lire_commune("99999", session=session)
    assert absente is None

    engine_sess = session.get_bind()
    session.close()
    if isinstance(engine_sess, Engine):
        engine_sess.dispose()
    engine.dispose()


def test_schema_pydantic_commune_valide() -> None:
    """Une commune conforme aux contraintes métier est validée.

    Returns:
        None: Aucune valeur renvoyée.
    """
    donnees = {
        "code_insee": "2A004",
        "nom": "Ajaccio",
        "departement": "2A",
        "pop_1911": 22000,
        "morts": 500,
        "taux": 22.7,
        "lat": 41.92,
        "lon": 8.73,
        "annexee_1914": 0,
    }
    schema = CommuneSchema.model_validate(donnees)
    assert schema.code_insee == "2A004"
    assert schema.nom == "Ajaccio"


def test_schema_pydantic_code_insee_invalide() -> None:
    """Un code INSEE malformé déclenche une erreur de validation.

    Returns:
        None: Aucune valeur renvoyée.
    """
    donnees = {
        "code_insee": "INVALIDE",
        "nom": "Test",
        "departement": "00",
        "pop_1911": 100,
        "morts": 10,
        "taux": 10.0,
        "lat": 45.0,
        "lon": 2.0,
        "annexee_1914": 0,
    }
    erreur_levee = False
    try:
        CommuneSchema.model_validate(donnees)
    except ValidationError:
        erreur_levee = True
    assert erreur_levee


def test_schema_pydantic_population_negative() -> None:
    """Une population négative ou nulle est refusée.

    Returns:
        None: Aucune valeur renvoyée.
    """
    donnees = {
        "code_insee": "01001",
        "nom": "Test",
        "departement": "01",
        "pop_1911": 0,
        "morts": 0,
        "taux": 0.0,
        "lat": 46.0,
        "lon": 5.0,
        "annexee_1914": 0,
    }
    erreur_levee = False
    try:
        CommuneSchema.model_validate(donnees)
    except ValidationError:
        erreur_levee = True
    assert erreur_levee


def test_valider_communes() -> None:
    """La fonction de validation fonctionne sur un DataFrame.

    Returns:
        None: Aucune valeur renvoyée.
    """
    df = pd.DataFrame(
        [
            {
                "code_insee": "50129",
                "nom": "Cherbourg",
                "departement": "50",
                "pop_1911": 43731,
                "morts": 1200,
                "taux": 27.4,
                "lat": 49.64,
                "lon": -1.62,
                "annexee_1914": 0,
            }
        ]
    )
    valides, invalides = valider_communes(df)
    assert valides == 1
    assert invalides == 0
    valides_vide, invalides_vide = valider_communes(pd.DataFrame())
    assert valides_vide == 0
    assert invalides_vide == 0
