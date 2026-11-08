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

### Sources

Le projet croise quatre sources publiques. `get_data` les télécharge dans `data/raw/`. Elles ne sont jamais mises sur Git.

| # | Source | Contenu | Utilisation |
| --- | --- | --- | --- |
| 1 | [Mémoire des hommes](https://www.memoiredeshommes.defense.gouv.fr) (ministère des Armées) | Base des Morts pour la France de 1914-1918, fiches validées. 2 archives zip, CSV séparés par `;`. | Un soldat par ligne : mention, naissance, décès, grade |
| 2 | Annotations collaboratives de Mémoire des hommes | 2 archives zip, saisies des bénévoles sur les fiches | Compléter les dates et lieux manquants (valeur la plus fréquente par fiche) |
| 3 | [EHESS, « Des villages de Cassini aux communes d'aujourd'hui »](https://didomena.ehess.fr/downloads/kd17cw827) | Noms historiques (Cassini, an III, 1801, 1999), code commune 2021, populations 1906, 1911 et 1921, positions en Lambert 93 | Population de 1911, position, lien entre ancien nom et commune actuelle |
| 4 | [INSEE, Code officiel géographique 2021](https://www.insee.fr/fr/statistiques/fichier/5057840/) | `commune2021.csv` et `mvtcommune2021.csv` | Communes renommées ou fusionnées après 1999, nom officiel 2021 |

### Nettoyage (`clean_data`)

`clean_data` produit `data/db.sqlite`. Cette base n'est pas versionnée et ne contient que les données filtrées.

1. **Filtre** : mention « Mort pour la France », pays de naissance France, hors outre-mer (départements 97 et 98).
2. **Complétion** avec les annotations : dates, lieux de naissance et de décès, grade. La date inconnue `0000-00-00` devient une valeur vide.
3. **Normalisation des noms** : accents, articles (« Andelys (Les) » → « les andelys »), arrondissements, St/Ste → saint/sainte, tirets et apostrophes.
4. **Rattachement soldat → commune**, dans cet ordre :
   - nom + département, dans Cassini (communes peuplées en 1911 prioritaires) puis dans la table INSEE ;
   - anciens départements : un soldat déclaré dans le Haut-Rhin (68) est cherché dans le Territoire de Belfort (90), dans la Seine (75) → 92 à 94, dans la Seine-et-Oise (78) → 91 à 95, dans l'Isère (38) → Rhône (69) ;
   - nom sans article, seulement s'il n'est pas ambigu ;
   - nom unique en France.
5. **Codes INSEE** ramenés au code de 2021 (communes déléguées, fusions).
6. **Population 1911 corrigée** si elle est incohérente : plus du double ou moins de la moitié de 1906 **et** de 1921 → moyenne de 1906 et 1921. 8 communes sont concernées.
7. **Valeurs hors période vidées** : naissance hors 1854-1904, décès hors 1914-1919, âge hors 15-60 ans. Les départements de décès invalides sont vidés ; le pays de décès vaut « France » quand le département est valide.
8. **Positions** Lambert 93 → latitude et longitude (pyproj).
9. **Communes de moins de 50 habitants** en 1911 retirées.

### Tables de `data/db.sqlite`

**`cleaned`** : un soldat par ligne.

| Colonne | Contenu |
| --- | --- |
| `code_insee` | Code INSEE 2021 de la commune de naissance |
| `departement` | Département de naissance |
| `annee_naissance`, `annee_deces`, `age` | Années et âge au décès |
| `grade` | Grade |
| `departement_deces`, `pays_deces` | Lieu de décès |

Les noms des soldats ne sont pas gardés : ils ne servent pas à l'analyse.

**`communes`** : une commune par ligne.

| Colonne | Contenu |
| --- | --- |
| `code_insee`, `nom`, `departement` | Identité de la commune (nom officiel 2021) |
| `pop_1911` | Population de 1911 |
| `lat`, `lon` | Position |
| `morts` | Morts pour la France nés dans la commune |
| `taux` | Morts pour 1 000 habitants de 1911 |
| `annexee_1914` | Alsace-Moselle (57, 67, 68), allemande en 1914 |

### Chiffres clés

- 1 217 388 soldats, dont 1 205 520 rattachés à une commune (99,03 %), répartis dans 34 583 communes.
- Taux national : 29,1 ‰. Sans l'Alsace-Moselle : 32 992 communes, 1 200 370 morts, 30,3 ‰.
- 74 soldats sans commune ni département ; 22 avec un pays de décès « Indéterminé ».
- Environ 0,7 % des soldats sont rattachés par leur nom seul.

### Limites

- **Naissance contre résidence** : la base donne la commune de naissance, rapportée à la population de résidence de 1911. Avec l'exode rural, cela gonfle les villages et baisse les villes.
- **Soldats non placés** : environ 1 % (noms illisibles, homonymes ambigus).
- **Communes absentes de Cassini** (ex. Ax-les-Thermes).
- **Communes récentes** : 428 à 500 soldats rattachés à des communes créées après 1911. Les communes créées entre 1880 et 1911 (ex. Bois-Colombes) sont mal séparées de leur commune mère.
- **Petits nombres** : taux extrêmes dans les petites communes.
- **Population étrangère** : les bassins miniers et industriels, avec beaucoup d'étrangers en 1911, ont des taux bas.
- **Alsace-Moselle** : 2,4 à 3,3 ‰ selon le département. C'est normal : ses hommes étaient mobilisés dans l'armée allemande.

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
│   │   ├── home.py          # mise en page et callback de la page d'accueil
│   │   └── about.py         # page « À propos » : méthode, sources et limites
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
    D --> G[pages/about.py]
    E --> F[components/]
```

### Partie données : `get_data` et `clean_data`

*Partie rédigée par David Benadon.*

### Partie dashboard

Le dashboard utilise [Dash](https://dash.plotly.com/) et [Plotly Express](https://plotly.com/python/plotly-express/).

#### Démarrage

`main.py` vérifie que la base existe (sinon il appelle `get_data()` puis `clean_data()`), lit les tables `communes` et `cleaned` avec `lire_table`, puis construit l'application dans `creer_app` : barre de navigation, en-tête, page affichée et pied de page. Un `dcc.Location` suit l'adresse de la page : le callback `afficher_page` affiche la page d'accueil sur `/` et la page « À propos » sur `/about`, et met en valeur le lien correspondant dans la barre de navigation (`creer_navbar`). Les deux tables sont chargées une seule fois en mémoire au démarrage : chaque changement de filtre ne fait que filtrer des DataFrames, sans relire la base.

#### Les composants (`src/components/`)

Chaque fichier contient une fonction `creer_...` qui reçoit des données déjà filtrées et renvoie un élément Dash ou une figure Plotly. Les composants ne connaissent pas les filtres, ce qui permet de les tester seuls.

| Fichier | Fonction | Rôle |
| --- | --- | --- |
| `navbar.py` | `creer_navbar(page_active)` | Liens vers les deux pages, celui de la page affichée mis en valeur |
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

### Distribution des taux

Hors Alsace-Moselle, l'histogramme des communes a un pic vers 35 ‰ (4 722 communes entre 30 et 35 ‰, 4 660 entre 35 et 40 ‰). Le taux médian d'une commune est de 36,7 ‰, au-dessus du taux national (30,3 ‰, pondéré par la population). Les petites communes rurales sont très nombreuses et ont des taux plus élevés : elles pèsent beaucoup dans l'histogramme, peu dans le taux national. La moitié des communes ont moins de 491 habitants en 1911.

À droite, une longue traîne de petites communes : 362 communes dépassent 80 ‰, 72 dépassent 100 ‰, jusqu'à 179,5 ‰ (effet des petits nombres).

### Géographie

La carte est foncée en Bretagne, dans le Massif central et dans l'Ouest rural. Elle est pâle à Paris, Lyon, Bordeaux, Marseille, sur la Côte d'Azur et dans le Nord minier.

| Rang | Département | Taux |
| --- | --- | --- |
| 1 | Lozère (48) | 50,5 ‰ |
| 2 | Mayenne (53) | 44,0 ‰ |
| 3 | Vendée (85) | 43,1 ‰ |
| 4 | Côtes-du-Nord, auj. Côtes-d'Armor (22) | 42,4 ‰ |
| 5 | Ardèche (07) | 41,4 ‰ |

En bas du classement : les Bouches-du-Rhône (16,3 ‰), la petite couronne parisienne (12,9 à 15,6 ‰) puis l'Alsace-Moselle (2,4 à 3,3 ‰), pour les raisons vues dans les limites. Les grandes villes sont sous le taux national : Paris 21,4 ‰, Bordeaux 19,9 ‰, Lyon 15,8 ‰, Nice 14,7 ‰, Marseille 13,9 ‰. Même chose pour le bassin minier et les villes industrielles : Lens 16,2 ‰, Liévin 17,8 ‰, Saint-Étienne 20,6 ‰, Le Creusot 21,2 ‰.

### Taille de commune

Taux pondérés (somme des morts / somme des populations), hors Alsace-Moselle :

| Taille en 1911 | Taux |
| --- | --- |
| Moins de 500 hab. | 38,9 ‰ |
| 500 à 2 000 hab. | 37,5 ‰ |
| 2 000 à 10 000 hab. | 30,8 ‰ |
| Plus de 10 000 hab. | 20,1 ‰ |

Le taux baisse quand la commune grandit. Trois raisons :

- les paysans servaient surtout dans l'infanterie, l'arme la plus exposée ;
- beaucoup d'ouvriers ont été rappelés dans les usines d'armement ;
- le biais naissance/résidence : un soldat né au village et parti en ville compte pour son village.

### Morts par année de décès

| Année | Morts |
| --- | --- |
| 1914 | 291 810 |
| 1915 | 325 341 |
| 1916 | 228 586 |
| 1917 | 138 388 |
| 1918 | 209 693 |
| 1919 | 17 482 |

Ces effectifs portent sur tous les soldats de la base, rattachés ou non à une commune. 6 088 soldats ont une année de décès inconnue.

- **1914** : très haut alors que la guerre ne dure que 5 mois (août-décembre). Ce sont les mois les plus meurtriers.
- **1915** : pic de la guerre.
- **1916** : encore très haut (Verdun, la Somme).
- **1917** : creux.
- **1918** : remontée, avec les offensives du printemps et de l'été.
- **1919** : morts de blessures ou de maladie.

L'âge médian au décès est de 27 ans (âge moyen 27,9 ans, âge connu pour 1 210 518 soldats).

### Comparaison historique

L'Ined estime entre 1,3 et 1,46 million le nombre de militaires français morts. Notre base ne garde que les Morts pour la France nés en France métropolitaine : 1 217 388 soldats, ce qui est cohérent avec cet ordre de grandeur. Le pic de 1915 et la hiérarchie régionale correspondent aussi à ce que l'on connaît.

### Conclusion

Le tribut de la Grande Guerre a surtout pesé sur la France rurale : villages de l'Ouest et du Massif central en tête, grandes villes et régions industrielles en bas.

## Copyright

Je certifie que le code de ce projet a été écrit par Yassine Moussa et moi, sauf les éléments listés ci-dessous.

J'ai utilisé une IA, Claude (Anthropic), pour l'audit de la base, le débogage et la relecture. Prompts principaux :

- vérification attentive de la base générée et recherche de bugs ;
- amélioration du rattachement des soldats à leur commune ;
- complétion des fiches avec les annotations ;

Éléments hors cours utilisés :

| Élément | Usage |
| --- | --- |
| Expressions régulières (`.str.replace(..., regex=True)`, `fullmatch`) | Normaliser les noms de communes, valider un code de département |
| `.str.normalize` / `encode` / `decode` | Retirer les accents |
| `where` | Garder une valeur ou la remplacer selon une condition |
| `merge` | Joindre soldats et table de correspondance des communes |
| `groupby().agg` nommé | Une ligne par commune avec des colonnes nommées |
| `removeprefix` | Retirer `POINT(` des positions |
| `split(expand=True)` | Séparer x et y d'une position en deux colonnes |
| `sort_values` | Faire passer les communes peuplées en premier |
| `drop_duplicates` | Garder une seule correspondance par nom et département |
| `set_index` | Transformer une table en dictionnaire pour `map` |
| `set_axis` | Renommer les colonnes avant de concaténer |
| `map` | Associer un code à une valeur (fusions, noms, morts) |
| `fillna` | Compléter une colonne avec une autre source |
| `pd.NA` | Valeur manquante pour les dates inconnues |
| `iloc` | Sélectionner des lignes par position dans les tests |
| `to_numpy` | Copier des valeurs sans aligner les index |
| `copy` | Ne pas modifier le DataFrame reçu |
| Opérateur `~` | Inverser un masque booléen |
| pyproj (`Transformer`) | Convertir Lambert 93 en latitude/longitude |
| SQLAlchemy (`create_engine`, `to_sql`, `read_sql`) | Écrire et lire la base SQLite |
| `zipfile` | Extraire les CSV des archives |
| `pathlib` | Manipuler les chemins de fichiers |
| `logging` | Masquer les messages du serveur werkzeug dans `main.py` |
| Annotations `tuple[...]` | Typer les bornes des tranches de population et les retours de fonctions |
| pytest `tmp_path` | Fichiers temporaires dans les tests |
| `monkeypatch` et `SimpleNamespace` | Simuler le réseau pour tester `get_data` sans connexion |
| `typing.cast` | Faire passer `mypy --strict` sur `branca.element.MacroElement` |

Licences des données : Code officiel géographique de l'INSEE sous Licence Ouverte. Pour Mémoire des hommes et l'EHESS, voir la page de la source.
