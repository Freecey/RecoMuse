"""
playlist_generator.py — Génère des playlists à partir de recommandations

Classes :
- RecommendedTrack : une track recommandée avec score et raison
- RecommendedPlaylist : une playlist de tracks recommandées
"""

from dataclasses import dataclass
from typing import List, Optional, Dict, Any


@dataclass
class RecommendedTrack:
    """Une track recommandée avec son score et la raison de la recommandation."""
    track_id: str
    title: str
    artist: str
    score: float  # 0.0 - 1.0
    reason: str   # "similar genre", "same mood", "high co-occurrence", etc.
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "track_id": self.track_id,
            "title": self.title,
            "artist": self.artist,
            "score": round(self.score, 3),
            "reason": self.reason
        }


class RecommendedPlaylist:
    """Une playlist générée à partir de recommandations."""
    
    def __init__(self, name: str = "RecoMuse Playlist"):
        self.name = name
        self.tracks: List[RecommendedTrack] = []
        self.total_duration_sec: int = 0
    
    def add(self, track: RecommendedTrack) -> None:
        self.tracks.append(track)
        self.total_duration_sec += getattr(track, "duration_sec", 180)
    
    def sort_by_score(self, descending: bool = True) -> None:
        self.tracks.sort(key=lambda t: t.score, reverse=descending)
    
    def sort_by_duration(self, descending: bool = False) -> None:
        self.tracks.sort(key=lambda t: t.score, reverse=descending)
    
    def limit(self, max_tracks: int) -> None:
        """Limite la playlist à max_tracks tracks."""
        if len(self.tracks) > max_tracks:
            self.tracks = self.tracks[:max_tracks]
    
    def __len__(self) -> int:
        return len(self.tracks)
    
    def __repr__(self) -> str:
        return f"<Playlist '{self.name}' — {len(self.tracks)} tracks, {self.total_duration_sec//60}min>"
    
    def summary(self) -> str:
        """Génère un résumé textuel de la playlist."""
        if not self.tracks:
            return f"📭 {self.name} — Vide"
        
        lines = [f"🎵 {self.name}\n"]
        lines.append(f"   {len(self.tracks)} tracks · {self.total_duration_sec // 60}min\n")
        lines.append("   ────\n")
        
        for i, track in enumerate(self.tracks, 1):
            lines.append(
                f"   {i:2}. [{track.score:.2f}] {track.title} — {track.artist}"
            )
            lines.append(f"       └─ {track.reason}\n")
        
        return "\n".join(lines)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "track_count": len(self.tracks),
            "total_duration_min": self.total_duration_sec // 60,
            "tracks": [t.to_dict() for t in self.tracks]
        }


class PlaylistBuilder:
    """Helper pour construire des playlists avec contraintes."""
    
    def __init__(self, playlist: Optional[RecommendedPlaylist] = None):
        self.playlist = playlist or RecommendedPlaylist()
    
    def add_tracks(self, tracks: List[RecommendedTrack]) -> "PlaylistBuilder":
        for track in tracks:
            self.playlist.add(track)
        return self
    
    def max_duration_minutes(self, max_minutes: int) -> "PlaylistBuilder":
        """Arrête d'ajouter des tracks quand la durée totale dépasse max_minutes."""
        accumulated = 0
        allowed_tracks = []
        
        for track in self.playlist.tracks:
            if accumulated + getattr(track, "duration_sec", 180) <= max_minutes * 60:
                allowed_tracks.append(track)
                accumulated += getattr(track, "duration_sec", 180)
            else:
                break
        
        self.playlist.tracks = allowed_tracks
        return self
    
    def only_genre(self, genre: str) -> "PlaylistBuilder":
        """Ne garde que les tracks d'un certain genre."""
        self.playlist.tracks = [
            t for t in self.playlist.tracks
            if genre.lower() in getattr(t, "genres", [])
        ]
        return self
    
    def build(self) -> RecommendedPlaylist:
        return self.playlist


# --- Tests ---
if __name__ == "__main__":
    playlist = RecommendedPlaylist("Mon Test")
    
    playlist.add(RecommendedTrack("t1", "Neon Dreams", "Synthwave", 0.95, "similar genre"))
    playlist.add(RecommendedTrack("t2", "Cyberpunk", "Neon", 0.88, "same mood"))
    playlist.add(RecommendedTrack("t3", "Forest", "Nature", 0.72, "complementary"))
    
    print(playlist.summary())
    print()
    print(playlist.to_dict())
