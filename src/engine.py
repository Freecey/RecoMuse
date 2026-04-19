"""
engine.py — RecoMuse Recommendation Engine

Moteur principal de recommandation qui orchestre :
- Chargement des tracks
- Calcul de similarité (content-based)
- Collaborative filtering (simplifié)
- Hybridation
- Génération de playlists
"""

import json
import math
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

try:
    from .similarity import combined_similarity, jaccard_similarity
    from .playlist_generator import RecommendedTrack, RecommendedPlaylist
except ImportError:
    # Allows running as script for demo
    from similarity import combined_similarity, jaccard_similarity
    from playlist_generator import RecommendedTrack, RecommendedPlaylist


class Track:
    """Représentation interne d'une track."""
    
    def __init__(self, data: Dict[str, Any]):
        self.id = data["id"]
        self.title = data["title"]
        self.artist = data["artist"]
        self.genre = data.get("genre", [])
        self.mood = data.get("mood", [])
        self.tempo = data.get("tempo", 100)
        self.duration_sec = data.get("duration_sec", 180)
        self.tags = data.get("tags", [])
        self.features = data.get("features", {})
        self._raw = data
    
    def to_dict(self) -> Dict[str, Any]:
        return self._raw
    
    def __repr__(self) -> str:
        return f"<Track '{self.title}' by {self.artist}>"


class RecommendationEngine:
    """
    Moteur de recommandation hybride.
    
    Combine :
    - Content-based filtering (features audio + tags)
    - Collaborative filtering (patterns simulés)
    """
    
    def __init__(self):
        self.tracks: Dict[str, Track] = {}
        self.track_ids: List[str] = []
        self._user_history_simulated: Dict[str, List[str]] = {}  # Simulé pour test
    
    def load_tracks(self, path: str) -> int:
        """Charge les tracks depuis un fichier JSON."""
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        for item in data:
            track = Track(item)
            self.tracks[track.id] = track
            self.track_ids.append(track.id)
        
        self._simulate_user_history()
        return len(self.tracks)
    
    def _simulate_user_history(self) -> None:
        """
        Simule un historique d'écoute pour le collaborative filtering.
        
        Dans un vrai système, ça viendrait de la vraie DB.
        Ici, on crée des "fausses" associations basées sur la similarité.
        """
        # Simule 3 "utilisateurs" avec des goûts différents
        self._user_history_simulated = {
            "user_synthwave": ["track_001", "track_007", "track_010", "track_003"],
            "user_chill": ["track_002", "track_004", "track_011", "track_013"],
            "user_energy": ["track_003", "track_008", "track_012", "track_019"],
        }
    
    def _content_based_score(
        self, 
        source: Track, 
        target: Track,
        weights: Optional[Dict[str, float]] = None
    ) -> float:
        """Score content-based entre deux tracks."""
        return combined_similarity(source._raw, target._raw, weights)
    
    def _collaborative_score(self, source: Track, target: Track) -> float:
        """
        Score collaborative filtering simplifié.
        
        Regarde si les tracks apparaissent ensemble dans les historiques simulés.
        """
        score = 0.0
        count = 0
        
        for user, history in self._user_history_simulated.items():
            if source.id in history and target.id in history:
                # Les deux tracks ont été écoutées par le même utilisateur
                pos_source = history.index(source.id)
                pos_target = history.index(target.id)
                
                # Plus les tracks sont proches dans l'historique, plus le score est haut
                proximity = 1.0 / (1.0 + abs(pos_source - pos_target))
                score += proximity
                count += 1
        
        return score / max(count, 1) if count > 0 else 0.0
    
    def find_similar(
        self,
        track_id: str,
        top_k: int = 5,
        method: str = "hybrid",  # "content", "collab", "hybrid"
        weights: Optional[Dict[str, float]] = None
    ) -> List[Tuple[Track, float]]:
        """
        Trouve les top_k tracks les plus similaires à une track donnée.
        
        Args:
            track_id: ID de la track de référence
            top_k: Nombre de recommandations à retourner
            method: "content", "collab", ou "hybrid"
            weights: Pondération pour la similarité combinée
        
        Returns:
            Liste de (Track, score) triée par score décroissant
        """
        if track_id not in self.tracks:
            raise ValueError(f"Track {track_id} non trouvée")
        
        source = self.tracks[track_id]
        scores: List[Tuple[Track, float]] = []
        
        for tid in self.track_ids:
            if tid == track_id:
                continue
            
            target = self.tracks[tid]
            
            if method == "content":
                score = self._content_based_score(source, target, weights)
            elif method == "collab":
                score = self._collaborative_score(source, target)
            else:  # hybrid
                cb = self._content_based_score(source, target, weights)
                cf = self._collaborative_score(source, target)
                score = 0.6 * cb + 0.4 * cf
            
            scores.append((target, score))
        
        # Tri par score décroissant
        scores.sort(key=lambda x: x[1], reverse=True)
        
        return scores[:top_k]
    
    def recommend(
        self,
        track_id: str,
        top_k: int = 5,
        method: str = "hybrid",
        include_reasons: bool = True
    ) -> List[RecommendedTrack]:
        """
        Recommande les top_k tracks les plus similaires.
        
        Args:
            track_id: ID de la track de référence
            top_k: Nombre de recommandations
            method: "content", "collab", ou "hybrid"
            include_reasons: Si True, génère des raisons pour chaque recommandation
        
        Returns:
            Liste de RecommendedTrack
        """
        if track_id not in self.tracks:
            raise ValueError(f"Track {track_id} non trouvée")
        
        source = self.tracks[track_id]
        similar = self.find_similar(track_id, top_k * 2, method)  # On en demande plus pour filtrer
        
        recommendations: List[RecommendedTrack] = []
        
        for track, score in similar[:top_k]:
            reason = "similar features"
            
            if include_reasons:
                # Génère une raison plus précise
                if jaccard_similarity(source.genre, track.genre) > 0.5:
                    reason = "similar genre"
                elif jaccard_similarity(source.mood, track.mood) > 0.5:
                    reason = "same mood"
                elif jaccard_similarity(source.tags, track.tags) > 0.3:
                    reason = "shared tags"
                elif abs(source.tempo - track.tempo) < 10:
                    reason = "similar tempo"
                else:
                    reason = "complementary vibes"
            
            recommendations.append(RecommendedTrack(
                track_id=track.id,
                title=track.title,
                artist=track.artist,
                score=score,
                reason=reason
            ))
        
        return recommendations
    
    def recommend_playlist(
        self,
        track_id: str,
        playlist_name: str = "RecoMuse Playlist",
        top_k: int = 10,
        method: str = "hybrid"
    ) -> RecommendedPlaylist:
        """Génère une playlist recommandée complète."""
        recs = self.recommend(track_id, top_k, method)
        
        playlist = RecommendedPlaylist(name=playlist_name)
        for rec in recs:
            # Enrich avec duration depuis la track réelle
            if rec.track_id in self.tracks:
                rec.duration_sec = self.tracks[rec.track_id].duration_sec
            playlist.add(rec)
        
        return playlist
    
    def get_track(self, track_id: str) -> Optional[Track]:
        """Récupère une track par son ID."""
        return self.tracks.get(track_id)
    
    def list_genres(self) -> List[str]:
        """Liste tous les genres uniques."""
        genres = set()
        for track in self.tracks.values():
            genres.update(track.genre)
        return sorted(genres)
    
    def stats(self) -> Dict[str, Any]:
        """Retourne des statistiques sur le dataset."""
        return {
            "total_tracks": len(self.tracks),
            "genres": len(self.list_genres()),
            "avg_duration_min": sum(t.duration_sec for t in self.tracks.values()) / max(len(self.tracks), 1) / 60,
            "tempo_range": (
                min(t.tempo for t in self.tracks.values()) if self.tracks else 0,
                max(t.tempo for t in self.tracks.values()) if self.tracks else 0
            )
        }


# --- Demo ---
if __name__ == "__main__":
    from pathlib import Path
    engine = RecommendationEngine()
    data_path = Path(__file__).parent.parent / "data" / "sample_tracks.json"
    engine.load_tracks(str(data_path))
    
    print("📊 Stats:", engine.stats())
    print()
    print("🎵 Liste des genres:", engine.list_genres())
    print()
    
    # Demo recommandation
    track = engine.get_track("track_001")
    print(f"🔍 Recommandations basées sur '{track.title}' ({track.artist}):\n")
    
    playlist = engine.recommend_playlist("track_001", top_k=5)
    print(playlist.summary())
