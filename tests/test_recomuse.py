"""
tests/test_recomuse.py — Tests unitaires pour RecoMuse

Run: cd ~/projects/recomuse && python -m pytest tests/ -v
"""

import pytest
import sys
from pathlib import Path

# Ajoute src au path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from similarity import (
    cosine_similarity, euclidean_distance, 
    pearson_correlation, jaccard_similarity, 
    combined_similarity
)
from playlist_generator import (
    RecommendedTrack, RecommendedPlaylist, PlaylistBuilder
)
from engine import RecommendationEngine, Track


# --- Fixtures ---

@pytest.fixture
def sample_tracks():
    return [
        {
            "id": "t1",
            "title": "Neon Dreams",
            "artist": "Synthwave Collective",
            "genre": ["synthwave", "electronic"],
            "mood": ["nostalgic", "energetic"],
            "tempo": 120,
            "duration_sec": 210,
            "tags": ["80s", "retro", "synth"],
            "features": {"danceability": 0.8, "energy": 0.7, "valence": 0.6, "acousticness": 0.1}
        },
        {
            "id": "t2",
            "title": "Midnight Rain",
            "artist": "Ambient Echo",
            "genre": ["ambient", "chillout"],
            "mood": ["calm", "melancholic"],
            "tempo": 75,
            "duration_sec": 285,
            "tags": ["rain", "night", "piano"],
            "features": {"danceability": 0.3, "energy": 0.2, "valence": 0.3, "acousticness": 0.6}
        },
        {
            "id": "t3",
            "title": "Electric Pulse",
            "artist": "Circuit Breaker",
            "genre": ["edm", "techno"],
            "mood": ["energetic", "euphoric"],
            "tempo": 140,
            "duration_sec": 195,
            "tags": ["club", "bass", "drops"],
            "features": {"danceability": 0.9, "energy": 0.95, "valence": 0.8, "acousticness": 0.05}
        },
    ]


@pytest.fixture
def engine(sample_tracks, tmp_path):
    """Engine pré-chargé avec les tracks de test."""
    # Écrit les tracks dans un fichier temporaire
    import json
    data_file = tmp_path / "tracks.json"
    data_file.write_text(json.dumps(sample_tracks))
    
    eng = RecommendationEngine()
    eng.load_tracks(str(data_file))
    return eng


# --- Tests Similarity ---

class TestCosineSimilarity:
    def test_identical_vectors(self):
        v = {"a": 1, "b": 2, "c": 3}
        assert cosine_similarity(v, v) == 1.0
    
    def test_opposite_vectors(self):
        v1 = {"a": 1, "b": 0}
        v2 = {"a": 0, "b": 1}
        result = cosine_similarity(v1, v2)
        assert 0.0 <= result <= 1.0
    
    def test_empty_vectors(self):
        assert cosine_similarity({}, {}) == 0.0
    
    def test_partial_overlap(self):
        v1 = {"a": 1, "b": 2}
        v2 = {"b": 3, "c": 4}
        result = cosine_similarity(v1, v2)
        assert 0.0 <= result <= 1.0


class TestEuclideanDistance:
    def test_identical_vectors(self):
        v = {"a": 1, "b": 2}
        assert euclidean_distance(v, v) == 0.0
    
    def test_max_distance(self):
        v1 = {"a": 0}
        v2 = {"a": 1}
        assert euclidean_distance(v1, v2) <= 1.0


class TestJaccardSimilarity:
    def test_identical_sets(self):
        assert jaccard_similarity(["a", "b"], ["a", "b"]) == 1.0
    
    def test_disjoint_sets(self):
        assert jaccard_similarity(["a"], ["b"]) == 0.0
    
    def test_partial_overlap(self):
        assert jaccard_similarity(["a", "b", "c"], ["b", "c", "d"]) == 2/4
    
    def test_empty_sets(self):
        assert jaccard_similarity([], []) == 0.0


class TestCombinedSimilarity:
    def test_identical_tracks(self):
        t1 = {
            "genre": ["synthwave"],
            "mood": ["energetic"],
            "tags": ["80s"],
            "features": {"danceability": 0.8}
        }
        assert combined_similarity(t1, t1) == 1.0


# --- Tests PlaylistGenerator ---

class TestRecommendedTrack:
    def test_to_dict(self):
        rt = RecommendedTrack("id1", "Title", "Artist", 0.95, "similar genre")
        d = rt.to_dict()
        assert d["track_id"] == "id1"
        assert d["title"] == "Title"
        assert d["score"] == 0.95


class TestRecommendedPlaylist:
    def test_add_and_sort(self):
        pl = RecommendedPlaylist("Test")
        pl.add(RecommendedTrack("t1", "A", "X", 0.5, "reason"))
        pl.add(RecommendedTrack("t2", "B", "Y", 0.9, "reason"))
        assert len(pl) == 2
        pl.sort_by_score()
        assert pl.tracks[0].score == 0.9
    
    def test_limit(self):
        pl = RecommendedPlaylist("Test")
        for i in range(10):
            pl.add(RecommendedTrack(f"t{i}", f"Track {i}", "Artist", 0.5, "reason"))
        pl.limit(3)
        assert len(pl) == 3
    
    def test_summary(self):
        pl = RecommendedPlaylist("Test")
        pl.add(RecommendedTrack("t1", "A", "X", 0.9, "genre"))
        summary = pl.summary()
        assert "Test" in summary
        assert "A" in summary


# --- Tests Engine ---

class TestEngine:
    def test_load_tracks(self, engine):
        assert len(engine.tracks) == 3
        assert "t1" in engine.track_ids
    
    def test_get_track(self, engine):
        t = engine.get_track("t1")
        assert t is not None
        assert t.title == "Neon Dreams"
    
    def test_get_track_not_found(self, engine):
        assert engine.get_track("nonexistent") is None
    
    def test_stats(self, engine):
        stats = engine.stats()
        assert stats["total_tracks"] == 3
        assert stats["avg_duration_min"] > 0
    
    def test_list_genres(self, engine):
        genres = engine.list_genres()
        assert "synthwave" in genres
        assert "ambient" in genres
    
    def test_recommend(self, engine):
        recs = engine.recommend("t1", top_k=2)
        assert len(recs) <= 2
        for rec in recs:
            assert rec.track_id != "t1"  # Ne se recommande pas lui-même
            assert 0.0 <= rec.score <= 1.0
    
    def test_recommend_invalid_id(self, engine):
        with pytest.raises(ValueError):
            engine.recommend("invalid_id")
    
    def test_recommend_playlist(self, engine):
        pl = engine.recommend_playlist("t1", top_k=2)
        assert len(pl) <= 2
        assert pl.name == "RecoMuse Playlist"
    
    def test_find_similar(self, engine):
        similar = engine.find_similar("t1", top_k=2)
        assert len(similar) <= 2
        assert all(t.id != "t1" for t, _ in similar)


# --- Run ---
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
