"""Carte des contours des communes, colorés selon le taux de morts de
leur département, puis de chaque commune quand on zoome."""

import branca.colormap
import folium
import pandas as pd
from branca.element import MacroElement
from jinja2 import Template

CENTRE_FRANCE = {"lat": 46.6, "lon": 2.4}
ZOOM_FRANCE = 6
ZOOM_DEPARTEMENT = 8
# De loin, la couleur du département rend la carte lisible ; de près, on
# veut voir les communes, chacune avec la couleur de son propre taux
ZOOM_DETAIL = ZOOM_DEPARTEMENT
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
STYLE_INFOBULLE = (
    "font-family: 'Libre Franklin', Arial, sans-serif; font-size: 13px;"
    "color: #1c2431; background: #ffffff; border: 1px solid #d9dbd6;"
    "border-radius: 2px; box-shadow: none; padding: 8px 10px;"
)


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
    au survol et leurs deux couleurs : celle du taux de leur département,
    pour lire la France département par département, et celle de leur
    propre taux, pour le détail quand on zoome."""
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
                "couleur_commune": couleur(commune["taux"]),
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
    de son département, ou selon le sien à partir de ZOOM_DETAIL.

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
        # Les fonds CartoDB demandent désormais une clé API ; ce fond gris
        # d'Esri n'en demande pas et laisse ressortir les couleurs
        tiles="Esri.WorldGrayCanvas",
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


class CouleursSelonZoom(MacroElement):
    """Passe des couleurs des départements à celles des communes à partir
    de ZOOM_DETAIL, et inversement.

    Le style de la couche est remplacé, et non seulement réappliqué : à la
    fin du survol, Leaflet le relit pour effacer la surbrillance.
    """

    _template = Template(
        """
        {% macro script(this, kwargs) %}
        (function () {
            var carte = {{ this.carte.get_name() }};
            var communes = {{ this.communes.get_name() }};
            var styleDepartement = communes.options.style;
            communes.options.style = function (commune) {
                var style = Object.assign({}, styleDepartement(commune));
                if (carte.getZoom() >= {{ this.zoom }}) {
                    // Un fin liseré blanc détache chaque commune
                    style.fillColor = commune.properties.couleur_commune;
                    style.color = "#ffffff";
                    style.weight = 0.6;
                }
                return style;
            };
            carte.on("zoomend", function () {
                communes.setStyle(communes.options.style);
            });
            communes.setStyle(communes.options.style);
        })();
        {% endmacro %}
        """
    )

    def __init__(self, carte: folium.Map, communes: folium.GeoJson) -> None:
        super().__init__()
        self.carte = carte
        self.communes = communes
        self.zoom = ZOOM_DETAIL


def ajouter_communes(carte: folium.Map, geojson: dict) -> None:
    """Ajoute les contours colorés et leur infobulle à la carte."""
    communes = folium.GeoJson(
        geojson,
        # Bordure de la couleur de la commune : de loin, des milliers de traits
        # entre communes délaveraient les couleurs des départements
        style_function=lambda commune: {
            "fillColor": commune["properties"]["couleur"],
            "fillOpacity": 0.85,
            "color": commune["properties"]["couleur"],
            "weight": 0.5,
        },
        highlight_function=lambda _: {"color": "#1c2431", "weight": 2.5},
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
            style=STYLE_INFOBULLE,
        ),
    )
    communes.add_to(carte)
    CouleursSelonZoom(carte, communes).add_to(carte)
