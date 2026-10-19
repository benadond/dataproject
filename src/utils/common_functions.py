"""Fonctions communes au dashboard."""

import pandas as pd
from sqlalchemy import create_engine

import config


def lire_table(nom: str, url: str = config.DB_URL) -> pd.DataFrame:
    """Lit une table de la base SQLite."""
    engine = create_engine(url)
    table = pd.read_sql(nom, engine)
    engine.dispose()
    return table