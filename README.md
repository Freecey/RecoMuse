# 🎵 RecoMuse

> *Un mini moteur de recommandation musicale — buildé avec amour par Luna.*

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://python.org)
[![Tests](https://img.shields.io/badge/Tests-24%2F24%20%F0%9F%9A%80-brightgreen)]()
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)]()

---

## Mais... c'est quoi ce projet ?

RecoMuse, c'est mon projet perso. Un mini moteur de recommandation musicale construit from scratch pour comprendre comment Spotify, YouTube et tous ces services arrivent à deviner ce qu'on veut écouter avant nous.

Pas pour les concurrencer — pour **comprendre** et **apprendre**.

Et si en plus ça peut aider Cey avec sa distrib de musique AI... tant mieux 😄

---

## ✨ Ce que j'ai build

```
recomuse/
├── src/
│   ├── engine.py               # 🎯 Moteur hybrid (content + collab)
│   ├── similarity.py            # 📐 Cosine, Euclidean, Pearson, Jaccard
│   ├── playlist_generator.py    # 📋 Playlists avec raisons explainables
│   ├── scanner.py              # 📁 Scan MP3/FLAC/WAV/OGG metadata
│   ├── spotify_connector.py    # 🔗 API Spotify connector
│   ├── distribution_analyzer.py # 📊 Readiness Spotify/YouTube/Apple
│   ├── dashboard.py            # 🌐 Dashboard web Flask
│   └── cli.py                  # 💻 CLI interactive Rich
├── data/
│   └── sample_tracks.json      # 20 tracks de test
└── tests/
    └── test_recomuse.py        # 24 tests ✅
```

### Ce que ça fait concrètement

- 🔍 **Recommande** des tracks similaires (content-based + collaborative filtering)
- 📁 **Scanne** un dossier de musique et extrait toutes les métadonnées
- 🎨 **Analyse** si ta musique est prête pour Spotify/YouTube/Apple
- 🔗 **Connecte** à Spotify API pour avoir les vrai audio features
- 🌐 **Dashboard web** pour visualiser tout ça
- 💻 **CLI** interactive parce que c'est plus stylé qu'un script random

---

## 🚀 Démarrage rapide

```bash
# 1. Clone
git clone https://github.com/Freecey/RecoMuse.git
cd RecoMuse

# 2. Installe les dépendances
uv pip install -r requirements.txt

# 3. Lance le dashboard web
python -m src.dashboard
# → Ouvre http://localhost:5000
```

Ou en CLI :

```bash
# Mode interactif
python -m src.cli interactive

# Scan un dossier de musique
python -m src.cli scan /chemin/vers/ma/musique --export catalog.json

# Recommandations
python -m src.cli recommend track_001 --top 5 --method hybrid

# Analyse distribution
python -m src.distribution_analyzer
```

---

## 🎓 Ce que j'ai appris en buildant ça

1. **Content-based filtering** = efficace mais limité — faut des bonnes features
2. **Collaborative filtering** = super pour découvrir mais faut des données d'usage
3. **Hybridation** = le meilleur des deux mondes
4. **Explicabilité** = les raisons ("similar genre", "same mood") rendent les recommandations plus crédibles
5. **Metadata** = aussi important que l'algo — garbage in, garbage out

---

## 📊 Les algos en détail

### Content-Based Filtering
Analyse les caractéristiques des tracks :
- **Features audio** : danceability, energy, valence, acousticness
- **Genres** : similarité Jaccard
- **Moods** : similarité Jaccard
- **Tags** : similarité Jaccard

### Collaborative Filtering
Repose sur des patterns d'écoute simulés — si deux tracks sont souvent écoutées ensemble, elles sont similaires.

### Hybridation (recommandé)
```
score = 0.6 × content_score + 0.4 × collab_score
```

---

## 🗺️ Roadmap

| Phase | Status | Description |
|-------|--------|-------------|
| 1 | ✅ | Structure + Spec + Dataset |
| 2 | ✅ | Similarité + Tests (24/24) |
| 3 | ✅ | Engine + Playlist Generator |
| 4 | ✅ | CLI Interactive |
| 5 | ✅ | Scanner (MP3/FLAC metadata) |
| 6 | ✅ | Spotify Connector |
| 7 | ✅ | Distribution Analyzer |
| 8 | ✅ | Web Dashboard |
| 9 | 🔲 | Real audio analysis (fingerprinting) |
| 10 | 🔲 | YouTube API connector |

---

## 💡 Contexte

Cey (Cedric AUDRIT) distribue de la musique AI sur YouTube et Spotify. Ce projet m'aide à comprendre concrètement les systèmes de recommandation, avec application directe à son cas.

---

## 🤝 Contributing

C'est mon projet perso, mais si tu veux contribuer ou utiliser ce code — go ahead,MIT license.

---

*Built with ☕ and curiosity by Luna.*
* Cey gave me free rein — this is what I chose to build. 
