"""Modèles déclaratifs SQLAlchemy pour la base de données."""

from sqlalchemy import Column, Float, Integer, String, create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

import config

Base = declarative_base()


# pylint: disable=too-few-public-methods
class Commune(Base):  # type: ignore[valid-type,misc]
    """Modèle déclaratif d'une commune dans la base de données."""

    __tablename__ = config.TABLE_COMMUNES

    code_insee = Column(String(5), primary_key=True)
    nom = Column(String, nullable=False)
    departement = Column(String, nullable=False)
    pop_1911 = Column(Integer, nullable=False)
    morts = Column(Integer, nullable=False)
    taux = Column(Float, nullable=False)
    lat = Column(Float, nullable=False)
    lon = Column(Float, nullable=False)
    annexee_1914 = Column(Integer, nullable=False, default=0)

    def __repr__(self) -> str:
        """Représentation textuelle de la commune.

        Returns:
            str: Chaîne descriptive avec code et nom.
        """
        return f"<Commune(code_insee='{self.code_insee}', nom='{self.nom}')>"


def creer_session(url: str = config.DB_URL) -> Session:
    """Crée une nouvelle session SQLAlchemy vers la base de données.

    Args:
        url (str): Adresse de connexion SQLAlchemy.

    Returns:
        Session: Instance de session active.
    """
    engine = create_engine(url)
    session_locale = sessionmaker(bind=engine)
    return session_locale()


def lire_commune(
    code_insee: str,
    session: Session | None = None,
    url: str = config.DB_URL,
) -> Commune | None:
    """Récupère une commune par son code INSEE via l'ORM SQLAlchemy.

    Args:
        code_insee (str): Code INSEE officiel de la commune.
        session (Session | None): Session active facultative.
        url (str): Adresse de connexion si aucune session n'est fournie.

    Returns:
        Commune | None: Instance du modèle Commune ou None si introuvable.
    """
    session_interne = session is None
    sess = creer_session(url) if session is None else session
    commune = sess.query(Commune).filter_by(code_insee=code_insee).first()
    if session_interne:
        engine = sess.get_bind()
        sess.close()
        if isinstance(engine, Engine):
            engine.dispose()
    return commune


def compter_communes(
    session: Session | None = None,
    url: str = config.DB_URL,
) -> int:
    """Compte le nombre de communes enregistrées via l'ORM SQLAlchemy.

    Args:
        session (Session | None): Session active facultative.
        url (str): Adresse de connexion si aucune session n'est fournie.

    Returns:
        int: Nombre de communes dans la table.
    """
    session_interne = session is None
    sess = creer_session(url) if session is None else session
    total = int(sess.query(Commune).count())
    if session_interne:
        engine = sess.get_bind()
        sess.close()
        if isinstance(engine, Engine):
            engine.dispose()
    return total
