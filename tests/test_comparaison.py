"""Tests de la page Comparaison src/pages/comparaison/layout.py."""

from collections.abc import Callable
from typing import Any, cast

import pandas as pd
import pytest
from dash import Dash

import config
from src.components.filtres import (
    MODE_COMMUNES,
    VALEUR_EXCLURE,
)
from src.pages.comparaison.layout import (
    creer_graphique,
    creer_page,
    enregistrer_callbacks,
    resumer,
)


def texte(composant: Any) -> str:
    """Le texte d'un composant Dash, sans les balises, espaces fines
    remplacées par des espaces ordinaires.

    Args:
        composant (object): Composant Dash à analyser.

    Returns:
        str: Texte extrait.
    """
    if isinstance(composant, str):
        return composant.replace(" ", " ")
    if isinstance(composant, list):
        return "".join(texte(enfant) for enfant in composant)
    return texte(composant.children)


def identifiants(composant: Any) -> list[str]:
    """Les identifiants de tous les composants, dans l'ordre de la page.

    Args:
        composant (object): Composant Dash à analyser.

    Returns:
        list[str]: Identifiants extraits.
    """
    trouves = [composant.id] if getattr(composant, "id", None) else []
    enfants = getattr(composant, "children", None)
    if not isinstance(enfants, list):
        enfants = [enfants] if enfants is not None else []
    for enfant in enfants:
        if not isinstance(enfant, str):
            trouves += identifiants(enfant)
    return trouves


def test_resumer(communes: pd.DataFrame) -> None:
    """Le taux global est pondéré par la population.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    phrase = texte(resumer(communes.iloc[[1, 3]]))
    # (1 350 + 20) morts pour (47 924 + 400) habitants
    assert phrase.startswith("Dans les 2 communes retenues, 1 370 Morts")
    assert "28,4 pour 1 000 habitants" in phrase


def test_resumer_vide(communes: pd.DataFrame) -> None:
    """Sans commune, le taux vaut zéro au lieu d'une division par zéro.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    assert "0,0 pour 1 000" in texte(resumer(communes.iloc[0:0]))


def test_creer_page(communes: pd.DataFrame) -> None:
    """La page contient les filtres, le résumé, graphiques et face-à-face.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    trouves = identifiants(creer_page(communes))
    assert [
        identifiant
        for identifiant in trouves
        if not identifiant.startswith("filtre-")
    ] == [
        "resume",
        "note-carte",
        "carte",
        "obs-carte",
        "histogramme",
        "obs-histogramme",
        "barres-tranches",
        "obs-barres",
        "ruralite",
        "obs-ruralite",
        "morts-par-annee",
        "obs-annees",
        "face-chiffres",
        "face-graph-annees",
        "face-graph-tranches",
        "face-obs",
        "en-resume",
    ]


def test_graphique_dans_un_cadre() -> None:
    """Dash 4 force la hauteur d'un graphique à 100 % de son parent et
    oublie sa classe : la hauteur vient donc d'un cadre autour de lui,
    sans quoi le graphique déborde sur les suivants.

    Returns:
        None: Aucune valeur renvoyée.
    """
    cadre = creer_graphique("histogramme")
    assert getattr(cadre, "className", None) == "graphique"
    assert cadre.children.id == "histogramme"
    assert cadre.children.style == {"height": "100%"}


TOUTES = list(config.TRANCHES_POPULATION)
EXCLURE = [VALEUR_EXCLURE]


@pytest.fixture(name="mettre_a_jour")
def fixture_mettre_a_jour(
    communes: pd.DataFrame,
    soldats: pd.DataFrame,
    contours: dict[str, dict[str, Any]],
    contours_departements: dict[str, dict[str, Any]],
) -> Callable[..., tuple[Any, ...]]:
    """Le callback des filtres, appelé sans lancer le serveur.

    Args:
        communes (pd.DataFrame): Communes de test.
        soldats (pd.DataFrame): Soldats de test.
        contours (dict[str, dict[str, Any]]): Contours de test.
        contours_departements (dict[str, dict[str, Any]]): Contours
            départementaux de test.

    Returns:
        Callable[..., Any]: Callback de test.
    """
    app = Dash(__name__)
    enregistrer_callbacks(
        app, communes, soldats, contours, contours_departements
    )
    for entry in app.callback_map.values():
        cb = entry["callback"].__wrapped__
        if cb.__name__ == "mettre_a_jour":
            return cast(Callable[..., tuple[Any, ...]], cb)
    raise RuntimeError("Callback mettre_a_jour introuvable")


@pytest.fixture(name="mettre_a_jour_face_a_face")
def fixture_mettre_a_jour_face_a_face(
    communes: pd.DataFrame,
    soldats: pd.DataFrame,
    contours: dict[str, dict[str, Any]],
    contours_departements: dict[str, dict[str, Any]],
) -> Callable[..., tuple[Any, ...]]:
    """Le callback du face-à-face, appelé sans lancer le serveur.

    Args:
        communes (pd.DataFrame): Communes de test.
        soldats (pd.DataFrame): Soldats de test.
        contours (dict[str, dict[str, Any]]): Contours de test.
        contours_departements (dict[str, dict[str, Any]]): Contours
            départementaux de test.

    Returns:
        Callable[..., Any]: Callback de test.
    """
    app = Dash(__name__)
    enregistrer_callbacks(
        app, communes, soldats, contours, contours_departements
    )
    for entry in app.callback_map.values():
        cb = entry["callback"].__wrapped__
        if cb.__name__ == "mettre_a_jour_face_a_face":
            return cast(Callable[..., tuple[Any, ...]], cb)
    raise RuntimeError("Callback mettre_a_jour_face_a_face introuvable")


def test_mettre_a_jour_par_defaut(mettre_a_jour: Callable[..., Any]) -> None:
    """Au départ : toute la France sauf l'Alsace-Moselle, carte centrée.

    Args:
        mettre_a_jour (Callable[..., Any]): Callback Dash testé.

    Returns:
        None: Aucune valeur renvoyée.
    """
    (
        resume,
        carte,
        histogramme,
        barres,
        ruralite,
        annees,
        obs_carte,
        obs_hist,
        obs_barres,
        obs_ruralite,
        obs_annees,
        note_carte,
    ) = mettre_a_jour(None, TOUTES, EXCLURE)
    assert texte(resume).startswith("Dans les 3 communes retenues, 71 370")
    assert "Paris" in carte
    assert "Strasbourg" not in carte
    assert "center: [46.6, 2.4]" in carte
    # 71 370 morts pour 2 936 434 habitants
    assert histogramme.layout.shapes[0].x0 == pytest.approx(24.3, abs=0.01)
    assert len(barres.data[0].x) == 4
    # Nuage ruralité : 3 départements (75, 50, 01)
    assert len(ruralite.data[0].x) == 3
    # Paris en 1914, Cherbourg deux fois en 1915 ; L'Abergement sans année
    assert list(annees.data[0].y) == [1, 2, 0, 0, 0, 0]
    assert "Taux les plus élevés" in texte(obs_carte)
    assert "Médiane de la sélection" in texte(obs_hist)
    assert "Écart entre « Moins de 500 hab. »" in texte(obs_barres)
    assert "Coefficient de corrélation" in texte(obs_ruralite)
    assert "Année la plus meurtrière" in texte(obs_annees)
    assert note_carte == ""


def test_mettre_a_jour_departement(mettre_a_jour: Callable[..., Any]) -> None:
    """Un département : tout se restreint à lui et la carte se recentre,
    mais la ligne de l'histogramme reste le taux de toute la France.

    Args:
        mettre_a_jour (Callable[..., Any]): Callback Dash testé.

    Returns:
        None: Aucune valeur renvoyée.
    """
    (
        resume,
        carte,
        histogramme,
        _barres,
        _ruralite,
        annees,
        obs_carte,
        _obs_hist,
        _obs_barres,
        obs_ruralite,
        _obs_annees,
        note_carte,
    ) = mettre_a_jour(["50"], TOUTES, EXCLURE)
    assert texte(resume).startswith("Dans les 1 communes retenues, 1 350")
    assert "center: [49.64, -1.62]" in carte
    assert "Paris" not in carte
    assert histogramme.layout.shapes[0].x0 == pytest.approx(24.3, abs=0.01)
    assert list(annees.data[0].y) == [0, 2, 0, 0, 0, 0]
    assert "morts pour 1 000 habitants" in texte(obs_carte)
    assert "Département 50" in texte(obs_ruralite)
    assert note_carte == ""


def test_mettre_a_jour_tranche(mettre_a_jour: Callable[..., Any]) -> None:
    """Le filtre de taille s'applique à tout, sauf aux barres par taille.

    Args:
        mettre_a_jour (Callable[..., Any]): Callback Dash testé.

    Returns:
        None: Aucune valeur renvoyée.
    """
    (
        resume,
        carte,
        _,
        barres,
        ruralite,
        annees,
        *_,
    ) = mettre_a_jour(None, ["Moins de 500 hab."], EXCLURE, MODE_COMMUNES)
    assert texte(resume).startswith("Dans les 1 communes retenues, 20 ")
    assert "Abergement" in carte
    assert "Paris" not in carte
    assert (barres.data[0].y > 0).sum() == 2
    # La ruralité compare toutes les tailles du territoire
    assert len(ruralite.data[0].x) == 3
    # Le seul soldat de L'Abergement n'a pas d'année de décès
    assert list(annees.data[0].y) == [0, 0, 0, 0, 0, 0]


def test_mettre_a_jour_mode_communes_france(
    mettre_a_jour: Callable[..., Any],
) -> None:
    """En mode Communes sur toute la France, une note prévient du délai.

    Args:
        mettre_a_jour (Callable[..., Any]): Callback Dash testé.

    Returns:
        None: Aucune valeur renvoyée.
    """
    *_, note_carte = mettre_a_jour(None, TOUTES, EXCLURE, MODE_COMMUNES)
    assert "33 000 communes" in note_carte


def test_mettre_a_jour_mode_detail_vide(
    mettre_a_jour: Callable[..., Any],
) -> None:
    """Si le menu de détail est vidé (None), le mode départements reprend.

    Args:
        mettre_a_jour (Callable[..., Any]): Callback Dash testé.

    Returns:
        None: Aucune valeur renvoyée.
    """
    _, carte, *_, note_carte = mettre_a_jour(None, TOUTES, EXCLURE, None)
    assert note_carte == ""
    assert "Paris" in carte


def test_mettre_a_jour_aucune_tranche(
    mettre_a_jour: Callable[..., Any],
) -> None:
    """Aucune taille cochée : aucune commune, et rien ne plante.

    Args:
        mettre_a_jour (Callable[..., Any]): Callback Dash testé.

    Returns:
        None: Aucune valeur renvoyée.
    """
    (
        resume,
        carte,
        _,
        _,
        _,
        annees,
        obs_carte,
        obs_hist,
        obs_barres,
        obs_ruralite,
        obs_annees,
        note_carte,
    ) = mettre_a_jour(None, [], EXCLURE)
    assert texte(resume).startswith("Dans les 0 communes retenues, 0 ")
    assert "Paris" not in carte
    assert sum(annees.data[0].y) == 0
    assert texte(obs_carte) == "Aucune commune sélectionnée."
    assert texte(obs_hist) == "Aucune commune sélectionnée."
    assert "Écart entre « Moins de 500 hab. »" in texte(obs_barres)
    assert texte(obs_ruralite) != ""
    assert texte(obs_annees) == "Aucun soldat dans la sélection."
    assert note_carte == ""


def test_face_a_face_nominal(
    mettre_a_jour_face_a_face: Callable[..., Any],
) -> None:
    """La comparaison de deux territoires renvoie chiffres, graphes et obs.

    Args:
        mettre_a_jour_face_a_face (Callable[..., Any]): Callback face-à-face
            testé.

    Returns:
        None: Aucune valeur renvoyée.
    """
    (
        chiffres,
        graph_annees,
        graph_tranches,
        obs,
    ) = mettre_a_jour_face_a_face("50", "75")
    chiffres_txt = texte(chiffres)
    assert "Manche" in chiffres_txt
    assert "Paris" in chiffres_txt
    assert "28,2" in chiffres_txt
    assert "24,2" in chiffres_txt
    assert len(graph_annees.data) == 2
    assert len(graph_tranches.data) == 2
    obs_txt = texte(obs)
    assert "Manche" in obs_txt
    assert "Paris" in obs_txt
    assert "points" in obs_txt
    assert "pertes en 1914" in obs_txt


def test_face_a_face_identique(
    mettre_a_jour_face_a_face: Callable[..., Any],
) -> None:
    """Comparer un territoire à lui-même affiche un message adapté.

    Args:
        mettre_a_jour_face_a_face (Callable[..., Any]): Callback face-à-face
            testé.

    Returns:
        None: Aucune valeur renvoyée.
    """
    *_, obs = mettre_a_jour_face_a_face("75", "75")
    obs_txt = texte(obs)
    assert "Vous comparez" in obs_txt
    assert "à lui-même" in obs_txt


def test_face_a_face_alsace(
    mettre_a_jour_face_a_face: Callable[..., Any],
) -> None:
    """Un territoire annexé déclenche une note explicative prudente.

    Args:
        mettre_a_jour_face_a_face (Callable[..., Any]): Callback face-à-face
            testé.

    Returns:
        None: Aucune valeur renvoyée.
    """
    *_, obs = mettre_a_jour_face_a_face("67", "75")
    obs_txt = texte(obs)
    assert "Alsace-Moselle" in obs_txt
    assert "armée allemande" in obs_txt


def test_face_a_face_france_entiere(
    mettre_a_jour_face_a_face: Callable[..., Any],
) -> None:
    """La France entière peut servir de territoire de référence.

    Args:
        mettre_a_jour_face_a_face (Callable[..., Any]): Callback face-à-face
            testé.

    Returns:
        None: Aucune valeur renvoyée.
    """
    chiffres, _, _, obs = mettre_a_jour_face_a_face("FRANCE", "50")
    chiffres_txt = texte(chiffres)
    assert "France entière" in chiffres_txt
    assert "Référence" in chiffres_txt
    assert "France entière" in texte(obs)
