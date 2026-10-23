"""Carte des contours des communes, colorés selon le taux de morts de
leur département."""

import branca.colormap
import folium
import pandas as pd

CENTRE_FRANCE = {"lat": 46.6, "lon": 2.4}
ZOOM_FRANCE = 6
ZOOM_DEPARTEMENT = 8
TITRE = "Morts pour la France pour 1 000 habitants de 1911"

# Dégradé de rouges monochrome, du plus clair au plus foncé, une couleur
# par tranche de 10 morts pour 1 000 habitants
PALETTE = [
    "#fff1ec",
    "#fdd3c4",
    "#f9a98f",
    "#f07c5e",
    "#de4e36",
    "#b92e22",
    "#8a1a16",
    "#5c0b0c",
]
# Au-delà de 80, il n'y a presque que des hameaux : sans plafond,
# l'échelle monte à 175 et toute la France paraît pâle
TAUX_MAX = 80
PAS = TAUX_MAX // len(PALETTE)


def couleur(taux: float) -> str:
    """Donne la couleur de la tranche du taux, la dernière au-delà de 80."""
    return PALETTE[min(int(taux // PAS), len(PALETTE) - 1)]


def separer_milliers(nombre: int) -> str:
    """Écrit 2888110 sous la forme « 2 888 110 »."""
    return f"{nombre:,}".replace(",", " ")


def taux_departements(communes: pd.DataFrame) -> dict[str, float]:
    """Calcule le taux de morts pour 1 000 habitants de chaque département,
    en additionnant les morts et la population de ses communes.

    Taux pondéré par la population, comme taux_global : la moyenne des
    taux ferait peser un hameau autant qu'une ville.
    """
    totaux = communes.groupby("departement")[["morts", "pop_1911"]].sum()
    taux = 1000 * totaux["morts"] / totaux["pop_1911"]
    return taux.fillna(0.0).to_dict()


def creer_contours(
    communes: pd.DataFrame, contours: dict[str, dict]
) -> dict:
    """Assemble le GeoJSON des communes affichées, avec ce qu'on montre
    au survol et leur couleur, celle du taux de leur département pour que
    la carte se lise département par département."""
    taux_dep = taux_departements(communes)
    elements = [
        {
            "type": "Feature",
            "geometry": contours[commune["code_insee"]],
            "properties": {
                "nom": commune["nom"],
                "departement": commune["departement"],
                "pop_1911": separer_milliers(commune["pop_1911"]),
                "morts": separer_milliers(commune["morts"]),
                "taux": f"{commune['taux']:.1f}",
                "taux_departement": f"{taux_dep[commune['departement']]:.1f}",
                "couleur": couleur(taux_dep[commune["departement"]]),
            },
        }
        for commune in communes.to_dict("records")
        if commune["code_insee"] in contours
    ]
    return {"type": "FeatureCollection", "features": elements}


def creer_carte(
    communes: pd.DataFrame,
    contours: dict[str, dict],
    recentrer: bool = False,
) -> folium.Map:
    """Dessine le contour de chaque commune, coloré selon le taux de morts
    de son département.

    Avec recentrer, la carte se centre sur les communes affichées, par
    exemple celles du département choisi.
    """
    centre, zoom = CENTRE_FRANCE, ZOOM_FRANCE
    if recentrer and not communes.empty:
        centre = {"lat": communes["lat"].mean(), "lon": communes["lon"].mean()}
        zoom = ZOOM_DEPARTEMENT
    carte = folium.Map(
        location=[centre["lat"], centre["lon"]],
        zoom_start=zoom,
        # Les fonds CartoDB demandent désormais une clé API
        tiles="OpenStreetMap",
        # Le canvas dessine les 35 000 communes bien plus vite que le SVG
        prefer_canvas=True,
    )
    geojson = creer_contours(communes, contours)
    # Sans commune, folium refuse une infobulle sur des champs absents
    if geojson["features"]:
        ajouter_communes(carte, geojson)
    legende = branca.colormap.StepColormap(
        PALETTE,
        index=list(range(0, TAUX_MAX + 1, PAS)),
        vmin=0,
        vmax=TAUX_MAX,
        caption=TITRE,
    )
    legende.add_to(carte)
    return carte


def ajouter_communes(carte: folium.Map, geojson: dict) -> None:
    """Ajoute les contours colorés et leur infobulle à la carte."""
    folium.GeoJson(
        geojson,
        style_function=lambda commune: {
            "fillColor": commune["properties"]["couleur"],
            "fillOpacity": 0.85,
            "color": "#7f7f7f",
            "weight": 0.2,
        },
        highlight_function=lambda _: {"color": "#000000", "weight": 2},
        tooltip=folium.GeoJsonTooltip(
            fields=[
                "nom",
                "departement",
                "pop_1911",
                "morts",
                "taux",
                "taux_departement",
            ],
            aliases=[
                "Commune :",
                "Département :",
                "Population en 1911 :",
                "Morts pour la France :",
                "Morts pour 1 000 hab. :",
                "Morts pour 1 000 hab. du département :",
            ],
        ),
    ).add_to(carte)
