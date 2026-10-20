# Le tribut de la Grande Guerre, commune par commune

Dashboard interactif qui mesure et cartographie les pertes humaines françaises de la Première Guerre mondiale à l'échelle des communes. Pour chaque commune, on rapporte le nombre de « Morts pour la France » nés dans la commune à sa population de 1911, le dernier recensement avant la guerre.

**Question centrale : quels territoires ont payé le plus lourd tribut, et le monde rural a-t-il été plus touché que les villes ?**

Projet réalisé par Yassine Moussa et David Benadon.

## Sommaire

- [User Guide](#user-guide)
- [Data](#data)
- [Developer Guide](#developer-guide)
- [Rapport d'analyse](#rapport-danalyse)
- [Copyright](#copyright)

## User Guide

### Vidéo de démonstration

*Lien à ajouter.*

### Prérequis

- [uv](https://docs.astral.sh/uv/), qui gère Python, l'environnement virtuel et les dépendances.
- Python 3.12 ou plus récent. Si besoin, uv installe tout seul la version indiquée dans `.python-version`.
- Une connexion internet au premier lancement, pour télécharger les données.

### Installation

```bash
git clone ssh://git.esiee.fr/benadond/projet-data.git
cd projet-data
uv sync
```

### Lancer le dashboard

```bash
uv run python main.py
```

Puis ouvrir **http://localhost:8050/** dans un navigateur.

Au premier lancement, la base `data/db.sqlite` n'existe pas encore : `main.py` télécharge alors les données brutes puis les nettoie avant d'ouvrir le dashboard. Cette étape prend quelques minutes. Les lancements suivants réutilisent la base et démarrent en quelques secondes.

Pour reconstruire la base à la main :

```bash
uv run python -m src.utils.get_data    # télécharge les données brutes dans data/raw/
uv run python -m src.utils.clean_data  # nettoie les données et remplit data/db.sqlite
```

### Utiliser le dashboard

Le haut de la page contient trois filtres qui s'appliquent à tous les graphiques :

- **Départements** : un ou plusieurs départements de naissance. Sans choix, toute la France est affichée. La carte se recentre sur les départements choisis.
- **Taille de la commune en 1911** : moins de 500, de 500 à 2 000, de 2 000 à 10 000 et plus de 10 000 habitants. Les quatre tailles sont cochées au départ.
- **Exclure l'Alsace-Moselle** : cochée par défaut. L'Alsace-Moselle était allemande en 1914 : ses soldats ont surtout combattu dans l'armée allemande et sont presque absents de la base des Morts pour la France, ce qui ferait croire à des taux très bas.

Sous les filtres, une ligne résume la sélection : nombre de communes, nombre de morts et taux global pour 1 000 habitants. Viennent ensuite quatre graphiques :

1. **La carte** : un point par commune, coloré selon son taux de morts pour 1 000 habitants. Le survol d'un point affiche le nom de la commune, son département, sa population de 1911, son nombre de morts et son taux.
2. **L'histogramme** : la répartition des communes selon leur taux. Une ligne en pointillé marque le taux de toute la France pour situer la sélection.
3. **Les barres par taille de commune** : le taux de morts des villages, des bourgs et des villes. Ce graphique ignore le filtre de taille, puisqu'il sert justement à comparer les tailles entre elles.
4. **Les morts par année de décès** : de 1914 à 1919, pour les soldats nés dans les communes affichées. Les soldats dont l'année de décès est inconnue (environ 5 000) ne sont pas comptés dans les barres.

### Lancer les tests

```bash
uv run pytest
```

## Data

Le projet croise quatre sources publiques :

| Source | Contenu | Utilisation |
| --- | --- | --- |
| [Mémoire des hommes](https://www.memoiredeshommes.defense.gouv.fr) (ministère des Armées) | Base des « Morts pour la France » de la Première Guerre mondiale et annotations des bénévoles | Un soldat par ligne : lieu et date de naissance, date et lieu de décès, grade |
| [EHESS, « Des villages de Cassini aux communes d'aujourd'hui »](https://didomena.ehess.fr/downloads/kd17cw827) | Historique des lieux habités de France, avec leurs anciens noms et leurs populations | Population de 1911, position géographique, lien entre ancien nom et commune actuelle |
| [INSEE, code officiel géographique 2021](https://www.insee.fr/fr/information/5057840) | Communes de 2021 et historique de leurs fusions et changements de nom | Rattacher chaque lieu de naissance à son code INSEE de 2021 |

Les données brutes sont téléchargées dans `data/raw/` et ne sont pas versionnées. Après nettoyage, la base SQLite `data/db.sqlite` (elle non plus pas versionnée) contient deux tables :

- **`cleaned`** : un Mort pour la France né en France métropolitaine par ligne, avec le code INSEE de sa commune de naissance, son département, ses années de naissance et de décès, son âge, son grade et son lieu de décès.
- **`communes`** : une commune par ligne, avec sa population de 1911, sa position, son nombre de morts et son taux pour 1 000 habitants.

## Developer Guide

### Architecture

```
projet-data/
├── main.py                  # point d'entrée : prépare la base puis lance Dash
├── config.py                # chemins, URL des sources, constantes, port du serveur
├── data/
│   ├── raw/                 # données brutes téléchargées (non versionnées)
│   └── db.sqlite            # base nettoyée (non versionnée)
├── src/
│   ├── components/          # un fichier par élément du dashboard
│   ├── pages/
│   │   └── home.py          # mise en page et callback de la page d'accueil
│   └── utils/
│       ├── get_data.py      # téléchargement des données brutes
│       ├── clean_data.py    # nettoyage et remplissage de la base
│       └── common_functions.py  # lecture de la base, filtres et calculs du dashboard
└── tests/                   # tests pytest
```

```mermaid
flowchart LR
    A[Sources en ligne] -->|get_data| B[data/raw/]
    B -->|clean_data| C[(data/db.sqlite)]
    C -->|lire_table| D[main.py]
    D --> E[pages/home.py]
    E --> F[components/]
```

### Partie données : `get_data` et `clean_data`

*Partie rédigée par David Benadon.*

### Partie dashboard

Le dashboard utilise [Dash](https://dash.plotly.com/) et [Plotly Express](https://plotly.com/python/plotly-express/).

#### Démarrage

`main.py` vérifie que la base existe (sinon il appelle `get_data()` puis `clean_data()`), lit les tables `communes` et `cleaned` avec `lire_table`, puis construit l'application dans `creer_app` : en-tête, page d'accueil et pied de page. Les deux tables sont chargées une seule fois en mémoire au démarrage : chaque changement de filtre ne fait que filtrer des DataFrames, sans relire la base.

#### Les composants (`src/components/`)

Chaque fichier contient une fonction `creer_...` qui reçoit des données déjà filtrées et renvoie un élément Dash ou une figure Plotly. Les composants ne connaissent pas les filtres, ce qui permet de les tester seuls.

| Fichier | Fonction | Rôle |
| --- | --- | --- |
| `header.py` | `creer_header()` | Titre et phrase d'introduction |
| `filtres.py` | `creer_filtres(departements)` | Menu des départements, cases des tailles de commune, case Alsace-Moselle |
| `carte.py` | `creer_carte(communes, recentrer)` | Carte `px.scatter_map`. L'échelle de couleur est bornée de 0 à 80, sinon quelques hameaux à plus de 150 rendraient toute la France pâle. Avec `recentrer=True`, la carte se centre sur la moyenne des positions des communes affichées, avec un zoom de 7,5 au lieu de 5,3. |
| `histogramme.py` | `creer_histogramme(communes, taux_national)` | Répartition des taux, axe limité à 0-120 pour ne pas écraser le graphique avec la traîne des hameaux, et ligne du taux national |
| `barres_tranches.py` | `creer_barres_tranches(communes)` | Taux de morts par taille de commune |
| `morts_par_annee.py` | `creer_morts_par_annee(soldats)` | Nombre de morts par année de décès, à partir de la table `cleaned` |
| `footer.py` | `creer_footer()` | Sources et auteurs |

#### Les calculs (`src/utils/common_functions.py`)

- `filtrer_communes` garde les communes des départements et des tailles choisis, et retire l'Alsace-Moselle si demandé. Une liste vide de départements veut dire « toute la France », alors qu'une liste vide de tailles ne garde aucune commune.
- `filtrer_morts` garde les soldats nés dans les communes affichées : ils suivent ainsi tous les filtres, et leur nombre est celui du résumé.
- `taux_global` et `taux_par_tranche` calculent des **taux pondérés par la population** : total des morts divisé par total des habitants, multiplié par 1 000. On ne fait jamais la moyenne des taux des communes, sinon un hameau de 50 habitants pèserait autant que Paris.
- `morts_par_annee` compte les morts de chaque année de 1914 à 1919, en gardant les années sans mort pour que l'axe ne change pas.

#### La page et son callback (`src/pages/home.py`)

`creer_page` place les filtres, le résumé et les quatre graphiques. `enregistrer_callbacks` déclare un seul callback, `mettre_a_jour`, qui reçoit les trois filtres et renvoie le résumé et les quatre figures :

```mermaid
flowchart LR
    F1[Départements] --> CB[mettre_a_jour]
    F2[Tailles] --> CB
    F3[Alsace-Moselle] --> CB
    CB --> R[Résumé]
    CB --> C[Carte]
    CB --> H[Histogramme]
    CB --> B[Barres par taille]
    CB --> M[Morts par année]
```

#### Ajouter un graphique

1. Créer `src/components/mon_graphique.py` avec une fonction `creer_mon_graphique(donnees) -> Figure`.
2. Si un calcul est nécessaire, l'écrire dans `src/utils/common_functions.py` pour pouvoir le tester à part.
3. Dans `src/pages/home.py`, ajouter un identifiant `ID_...`, un `dcc.Graph(id=ID_...)` dans `creer_page`, puis un `Output(ID_..., "figure")` et la figure renvoyée dans `mettre_a_jour`.
4. Ajouter un test dans `tests/test_components.py`.

#### Configuration

Les constantes du dashboard sont dans `config.py` : `TRANCHES_POPULATION` (tailles de commune), `ALSACE_MOSELLE`, `HOST`, `PORT` et `DEBUG`. Pour activer le rechargement automatique pendant le développement, passer `DEBUG` à `True`.

## Rapport d'analyse

*À compléter.*

## Copyright

*À compléter.*
