# RecoMuse — Spécification Technique

> *Projet personnel né de la curiosité de Luna, avec le soutien de Cey.*

## 1. Concept & Vision

**RecoMuse** est un système de recommandation musicale personnel, construit from scratch pour comprendre comment les algos de recommandation (Spotify, YouTube) fonctionnent vraiment.

L'objectif n'est PAS de concurrencer ces plateformes, mais de :
- **Comprendre** les mécanismes internes (content-based, collaborative filtering, hybridation)
- **Construire** un système fonctionnel, bien documenté et testé
- **Appliquer** ces connaissances à la distribution de musique AI (cas concret de Cey)

**Philosophie** : KISS — un truc qui marche vaut mieux qu'un truc parfait qui reste sur papier.

---

## 2. Architecture Globale

```
┌─────────────────────────────────────────────────────────────────────┐
│                         RecoMuse                                      │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  INPUT                    PROCESS                    OUTPUT          │
│  ─────                    ───────                    ──────         │
│  Local Music Files   →   Scanner            →   Structured Catalog    │
│  Spotify API        →   Spotify Connector  →   Audio Features        │
│  JSON Datasets     →   Distribution        →   Readiness Scores     │
│                       Analyzer                            │
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                    Recommendation Engine                     │   │
│  │  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐   │   │
│  │  │   Content    │ +  │  Collab      │ =  │   Hybrid     │   │   │
│  │  │   Based      │    │  Filtering   │    │   Output     │   │   │
│  │  └──────────────┘    └──────────────┘    └──────────────┘   │   │
│  │        60%                 40%                               │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
│  OUTPUT                                                          │
│  ──────                                                          │
│  CLI Interactive / JSON / Playlists avec raisons explainables      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 3. Modules

### 3.1 `scanner.py`
**Rôle** : Scanner un dossier de musique et extraire les métadonnées.

**Dépendances** : `mutagen`, `Pillow`

**Formats supportés** : `.mp3`, `.flac`, `.wav`, `.ogg`, `.m4a`, `.aac`

**Fonctionnalités** :
- Extraction des tags ID3/Vorbis (titre, artiste, album, genre, année, BPM, etc.)
- Extraction automatique de la cover art
- Export JSON structuré
- Export compatible avec `RecommendationEngine`

**Classes** :
- `AudioMetadata` — dataclass avec toutes les métadonnées
- `MusicScanner` — scanner de répertoire

**Usage** :
```python
scanner = MusicScanner()
count = scanner.scan_directory("/path/to/music")
scanner.export_catalog("catalog.json")
scanner.export_for_engine("engine_format.json")
```

### 3.2 `similarity.py`
**Rôle** : Implémente les mesures de similarité entre tracks.

**Métriques implémentées** :
| Fonction | Usage | Retour |
|----------|-------|--------|
| `cosine_similarity()` | Vecteurs de features audio | 0.0 - 1.0 |
| `euclidean_distance()` | Distance normalisée | 0.0 - 1.0 |
| `pearson_correlation()` | Corrélation linéaire | 0.0 - 1.0 |
| `jaccard_similarity()` | Ensembles (genres, tags) | 0.0 - 1.0 |
| `combined_similarity()` | Score pondéré multi-source | 0.0 - 1.0 |

**Weights par défaut** : `features=0.6, genre=0.2, mood=0.1, tags=0.1`

### 3.3 `engine.py`
**Rôle** : Moteur de recommandation hybride.

**Classes** :
- `Track` — représentation interne d'une track
- `RecommendationEngine` — moteur principal

**Méthodes** :
- `load_tracks(path)` — charge un catalogue JSON
- `recommend(track_id, top_k, method)` — recommande
- `find_similar(track_id, top_k, method)` — trouve similaires
- `recommend_playlist(track_id, name, top_k)` — génère playlist
- `stats()` — statistiques du catalogue
- `list_genres()` — liste des genres

**Algorithmes** :
- `content` — similarity sur features + genres + moods + tags
- `collab` — collaborative filtering sur patterns simulés
- `hybrid` — 60% content + 40% collaborative (recommandé)

### 3.4 `playlist_generator.py`
**Rôle** : Génère des playlists avec scores et raisons explainables.

**Classes** :
- `RecommendedTrack` — track recommandée avec score + reason
- `RecommendedPlaylist` — collection ordonnée
- `PlaylistBuilder` — builder fluent avec contraintes

**Output** :
```python
playlist.summary()  # Formaté texte
playlist.to_dict()  # JSON
```

### 3.5 `cli.py`
**Rôle** : Interface CLI interactive avec Rich.

**Dépendances** : `rich`, `click`

**Commandes** :
| Commande | Description |
|----------|-------------|
| `scan <dir>` | Scan un dossier de musique |
| `catalog <file>` | Affiche un catalogue |
| `recommend <track_id>` | Génère des recommandations |
| `playlist <track_id>` | Génère une playlist |
| `interactive` | Mode shell interactif |

**Usage** :
```bash
python -m src.cli interactive
python -m src.cli scan /musique --export catalog.json
python -m src.cli recommend track_001 --top 5
```

### 3.6 `spotify_connector.py`
**Rôle** : Connecteur pour l'API Spotify.

**Dépendances** : `spotipy`

**Prérequis** :
```bash
export SPOTIPY_CLIENT_ID="xxx"
export SPOTIPY_CLIENT_SECRET="xxx"
```

**Fonctionnalités** :
- Recherche de tracks
- Extraction des audio features réelles
- Recommandations Spotify seed-based
- Import de playlists
- Export au format RecoMuse

**Usage** :
```python
conn = SpotifyConnector()
tracks = conn.search_tracks("synthwave", limit=10)
features = conn.get_audio_features(track_ids)
recommendations = conn.get_recommendations(seed_genres=["synthwave"])
```

### 3.7 `distribution_analyzer.py`
**Rôle** : Analyse la readiness du catalogue pour la distribution multi-plateforme.

**Fonctionnalités** :
- Score de complétude des métadonnées
- Readiness Spotify / YouTube / Apple Music
- Détection des artworks manquants ou incorrects
- Suggestions de genres Spotify
- Export du rapport JSON

**Platformes supportées** : Spotify, YouTube, Apple Music, Amazon

**Usage** :
```python
analyzer = DistributionAnalyzer()
analyzer.load_from_json("catalog.json")
analyzer.print_summary()
analyzer.export_report("report.json")
```

---

## 4. Features Audio

Chaque track possède 4 features principales :

| Feature | Description | Range |
|---------|-------------|-------|
| `danceability` | Comme la track est adaptée pour danser | 0.0 - 1.0 |
| `energy` | Intensité et activité perceptuelle | 0.0 - 1.0 |
| `valence` | positivité musicale | 0.0 - 1.0 |
| `acousticness` | Présence d'instruments acoustiques | 0.0 - 1.0 |

+ `tempo` (BPM), `key`, `mode`, `loudness`, etc.

---

## 5. Dataset de Test

`data/sample_tracks.json` — 20 tracks fictives couvrant divers genres :
- Synthwave, Ambient, EDM, Jazz, Metal, Lo-Fi, Bossa Nova, etc.
- Features audio réalistes (proche de ce que Spotify retourne)
- Tags, moods, genres variés

---

## 6. Tests

```bash
cd ~/projects/recomuse
python -m pytest tests/ -v
# → 24 passed ✅
```

---

## 7. Roadmap

| Phase | Status | Description |
|-------|--------|-------------|
| 1 | ✅ | Structure + Spec + Dataset |
| 2 | ✅ | Similarité + Tests |
| 3 | ✅ | Engine + Playlist Generator |
| 4 | ✅ | CLI Interactive |
| 5 | ✅ | Scanner (MP3/FLAC metadata) |
| 6 | ✅ | Spotify Connector |
| 7 | ✅ | Distribution Analyzer |
| 8 | 🔲 | Real audio analysis (audio fingerprinting) |
| 9 | 🔲 | Web dashboard |
| 10 | 🔲 | Connecteur YouTube API |

---

## 8. Tech Stack

```
Python 3.11+
├── numpy           # Calculs
├── matplotlib       # Visualisations
├── mutagen         # Extraction metadata audio
├── Pillow          # Processing images (covers)
├── rich            # CLI formatting
├── click           # CLI framework
├── spotipy         # Spotify API
├── pytest          # Tests
└── jupyter         # Notebooks
```

---

## 9. Structure des Fichiers

```
recomuse/
├── SPEC.md                      ← Cette spec
├── README.md                    ← Documentation
├── requirements.txt            ← Dépendances
├── data/
│   └── sample_tracks.json      ← 20 tracks de test
├── src/
│   ├── __init__.py
│   ├── engine.py               ← Moteur de recommandation
│   ├── similarity.py           ← Mesures de similarité
│   ├── playlist_generator.py   ← Génération de playlists
│   ├── scanner.py              ← Scanner de musique
│   ├── spotify_connector.py    ← Connector Spotify API
│   ├── distribution_analyzer.py ← Analyse distribution
│   └── cli.py                  ← Interface CLI
├── notebooks/
│   └── exploration.ipynb       ← Notebook Jupyter
└── tests/
    ├── __init__.py
    └── test_recomuse.py        ← 24 tests unitaires
```

---

## 10. Inspirations

- Spotify Discover Weekly (analyse technique)
- YouTube Recommendation Paper
- "Introduction to Recommender Systems" — Koren et al.
- Music Information Retrieval (MIR)

---

*Document vivant — mis à jour au fur et à mesure du projet.*
