"""Filtres qui pilotent la carte et l'histogramme."""

from dash import dcc, html

import config

ID_DEPARTEMENTS = "filtre-departements"
ID_TRANCHES = "filtre-tranches"
ID_ANNEXEES = "filtre-annexees"
VALEUR_EXCLURE = "exclure"


def libelle_departement(code: str) -> str:
    """Remet le zéro devant les codes à un chiffre (1 devient 01)."""
    return code.zfill(2)


def creer_filtres(departements: list[str]) -> html.Aside:
    """Crée le menu des départements, les tailles de commune et la case
    pour exclure l'Alsace-Moselle."""
    codes = sorted(departements, key=libelle_departement)
    return html.Aside(
        [
            html.Label("Départements de naissance", htmlFor=ID_DEPARTEMENTS),
            dcc.Dropdown(
                id=ID_DEPARTEMENTS,
                options=[
                    {"label": libelle_departement(code), "value": code}
                    for code in codes
                ],
                multi=True,
                placeholder="Toute la France",
                className="menu-departements",
            ),
            html.Label("Taille de la commune en 1911", htmlFor=ID_TRANCHES),
            dcc.Checklist(
                id=ID_TRANCHES,
                options=list(config.TRANCHES_POPULATION),
                value=list(config.TRANCHES_POPULATION),
                inline=True,
                className="tailles",
            ),
            html.Label("Territoires annexés"),
            dcc.Checklist(
                id=ID_ANNEXEES,
                options=[
                    {
                        "label": (
                            "Exclure l'Alsace-Moselle (allemande en 1914)"
                        ),
                        "value": VALEUR_EXCLURE,
                    }
                ],
                value=[VALEUR_EXCLURE],
            ),
            html.P(
                "Les soldats d'Alsace-Moselle ont surtout combattu dans "
                "l'armée allemande : ils sont presque absents de la base, "
                "ce qui ferait croire à des taux très bas.",
                className="note",
            ),
        ],
        className="filtres",
    )
