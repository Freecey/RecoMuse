"""
spotify_connector.py — RecoMuse Spotify API Connector

Connecte RecoMuse à l'API Spotify pour :
- Importer des tracks avec audio features réelles
- Obtenir des recommandations Spotify
- Synchroniser des playlists
- Enrichir le catalogue local avec les données Spotify

Prérequis :
1. Créer une app sur https://developer.spotify.com/dashboard
2. Obtenir CLIENT_ID et CLIENT_SECRET
3. pip install spotipy

Usage:
    export SPOTIPY_CLIENT_ID="xxx"
    export SPOTIPY_CLIENT_SECRET="xxx"
    python -m src.spotify_connector
"""

import os
import json
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

# Spotify API client
try:
    import spotipy
    from spotipy.oauth2 import SpotifyClientCredentials, SpotifyOAuth
    from spotipy.exceptions import SpotifyException
    SPOTIPY_AVAILABLE = True
except ImportError:
    SPOTIPY_AVAILABLE = False

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


@dataclass
class SpotifyCredentials:
    """Credentials Spotify."""
    client_id: str
    client_secret: str
    redirect_uri: str = "http://localhost:8888/callback"
    scope: str = "user-read-private user-library-read playlist-read-private user-top-read"


class SpotifyConnector:
    """
    Connector pour l'API Spotify.
    
    Utilise le Client Credentials flow pour accéder aux données publiques
    (audio features, recommandations) sans interaction utilisateur.
    
    Pour accéder aux données privées (playlists personnelles), utiliser
    Authorization Code flow avec refresh token.
    """
    
    def __init__(self, client_id: Optional[str] = None, 
                 client_secret: Optional[str] = None,
                 credentials: Optional[SpotifyCredentials] = None):
        
        if not SPOTIPY_AVAILABLE:
            raise ImportError("spotipy requis: pip install spotipy")
        
        if credentials:
            self.client_id = credentials.client_id
            self.client_secret = credentials.client_secret
            self.redirect_uri = credentials.redirect_uri
            self.scope = credentials.scope
        else:
            self.client_id = client_id or os.environ.get("SPOTIPY_CLIENT_ID")
            self.client_secret = client_secret or os.environ.get("SPOTIPY_CLIENT_SECRET")
            self.redirect_uri = "http://localhost:8888/callback"
            self.scope = "user-read-private user-library-read playlist-read-private user-top-read"
        
        if not self.client_id or not self.client_secret:
            raise ValueError(
                "SPOTIPY_CLIENT_ID et SPOTIPY_CLIENT_SECRET doivent être définis.\n"
                "Crée une app sur https://developer.spotify.com/dashboard"
            )
        
        self._client = None
        self._user_client = None
    
    @property
    def client(self):
        """Lazy initialization du client."""
        if self._client is None:
            auth = SpotifyClientCredentials(
                client_id=self.client_id,
                client_secret=self.client_secret
            )
            self._client = spotipy.Spotify(auth_manager=auth)
        return self._client
    
    def test_connection(self) -> Dict[str, Any]:
        """Test la connexion et retourne les infos du client."""
        try:
            user = self.client.current_user()
            return {"status": "ok", "user": user["id"]}
        except Exception as e:
            return {"status": "error", "message": str(e)}
    
    def search_tracks(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Recherche des tracks sur Spotify.
        
        Args:
            query: Requête de recherche (artist, track name, etc.)
            limit: Nombre de résultats (max 50)
        
        Returns:
            Liste de tracks avec métadonnées complètes
        """
        results = self.client.search(q=query, limit=limit, type="track")
        
        tracks = []
        for item in results.get("tracks", {}).get("items", []):
            if item:  # Sometimes None
                tracks.append(self._parse_track(item))
        
        return tracks
    
    def get_audio_features(self, track_ids: List[str]) -> Dict[str, Dict[str, Any]]:
        """
        Récupère les audio features pour une liste de tracks.
        
        Args:
            track_ids: Liste de Spotify track IDs (max 100 par appel)
        
        Returns:
            Dict {track_id: features}
        """
        # Spotify API limit = 100 per call
        all_features = {}
        
        for i in range(0, len(track_ids), 100):
            batch = track_ids[i:i+100]
            features = self.client.audio_features(batch)
            
            for feat in features:
                if feat:  # Can be None for invalid IDs
                    all_features[feat["id"]] = feat
        
        return all_features
    
    def get_track_with_features(self, track_id: str) -> Optional[Dict[str, Any]]:
        """
        Récupère une track complète avec audio features.
        """
        try:
            track_data = self.client.track(track_id)
            features = self.client.audio_features([track_id])[0]
            
            if not track_data:
                return None
            
            result = self._parse_track(track_data)
            
            if features:
                result["features"] = {
                    "danceability": features.get("danceability", 0.5),
                    "energy": features.get("energy", 0.5),
                    "valence": features.get("valence", 0.5),
                    "acousticness": features.get("acousticness", 0.5),
                    "instrumentalness": features.get("instrumentalness", 0.0),
                    "speechiness": features.get("speechiness", 0.0),
                    "liveness": features.get("liveness", 0.5),
                    "tempo": features.get("tempo", 120),
                    "key": features.get("key", 0),
                    "mode": features.get("mode", 0),
                    "time_signature": features.get("time_signature", 4),
                    "loudness": features.get("loudness", -10),
                }
                result["tempo"] = int(features.get("tempo", 120))
            
            return result
            
        except SpotifyException as e:
            print(f"Error fetching track {track_id}: {e}")
            return None
    
    def get_recommendations(
        self,
        seed_tracks: Optional[List[str]] = None,
        seed_artists: Optional[List[str]] = None,
        seed_genres: Optional[List[str]] = None,
        limit: int = 20,
        **audio_params
    ) -> List[Dict[str, Any]]:
        """
        Obtient des recommandations Spotify basées sur seeds.
        
        Args:
            seed_tracks: IDs de tracks seed (max 5)
            seed_artists: IDs d'artists seed (max 5)  
            seed_genres: Genres seed (max 5)
            limit: Nombre de recommandations (max 100)
            **audio_params: Filtres audio (e.g., min_energy=0.5, max_tempo=140)
        
        Returns:
            Liste de tracks recommandées avec features
        """
        seeds = {}
        if seed_tracks:
            seeds["seed_tracks"] = seed_tracks[:5]
        if seed_artists:
            seeds["seed_artists"] = seed_artists[:5]
        if seed_genres:
            seeds["seed_genres"] = seed_genres[:5]
        
        if not seeds:
            raise ValueError("Au moins un seed requis (tracks, artists, ou genres)")
        
        # Build recommendation params
        rec_params = {"limit": min(limit, 100)}
        rec_params.update(seeds)
        rec_params.update(audio_params)
        
        results = self.client.recommendations(**rec_params)
        
        tracks = []
        for item in results.get("tracks", []):
            if item:
                tracks.append(self._parse_track(item, with_features=True))
        
        return tracks
    
    def get_audio_features_for_tracks(self, tracks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Enrichit une liste de tracks avec leurs audio features.
        
        Args:
            tracks: Liste de tracks (doit avoir 'id' Spotify)
        
        Returns:
            Liste de tracks enrichie avec 'features' et 'tempo'
        """
        track_ids = [t["id"] for t in tracks if "id" in t]
        features_map = self.get_audio_features(track_ids)
        
        for track in tracks:
            tid = track.get("id")
            if tid in features_map:
                feat = features_map[tid]
                track["features"] = {
                    "danceability": feat.get("danceability", 0.5),
                    "energy": feat.get("energy", 0.5),
                    "valence": feat.get("valence", 0.5),
                    "acousticness": feat.get("acousticness", 0.5),
                    "instrumentalness": feat.get("instrumentalness", 0.0),
                    "speechiness": feat.get("speechiness", 0.0),
                    "liveness": feat.get("liveness", 0.5),
                }
                track["tempo"] = int(feat.get("tempo", 120))
        
        return tracks
    
    def _parse_track(self, item: Dict, with_features: bool = False) -> Dict[str, Any]:
        """Parse un item track Spotify en format standard."""
        artists = [a["name"] for a in item.get("artists", [])]
        genres = []  # Spotify ne retourne pas les genres dans la track, seulement pour artists
        
        return {
            "id": f"spotify_{item['id']}",
            "spotify_id": item["id"],
            "title": item.get("name", "Unknown"),
            "artist": artists[0] if artists else "Unknown",
            "artists": artists,
            "album": item.get("album", {}).get("name", "") if item.get("album") else "",
            "genre": genres,
            "mood": [],
            "tags": [],
            "duration_sec": item.get("duration_ms", 0) // 1000,
            "year": None,  # Spotify ne donne pas l'année directement
            "track_number": item.get("track_number"),
            "disc_number": item.get("disc_number"),
            "explicit": item.get("explicit", False),
            "preview_url": item.get("preview_url"),
            "external_urls": item.get("external_urls", {}),
            "cover_url": self._get_cover_url(item),
            "features": {},  # Sera rempli par get_audio_features_for_tracks
            "tempo": 120,  # Default, sera rempli si with_features=True
        }
    
    def _get_cover_url(self, item: Dict) -> Optional[str]:
        """Extrait l'URL de la cover depuis l'album."""
        album = item.get("album", {})
        images = album.get("images", [])
        if images:
            return images[0].get("url")
        return None
    
    def import_playlist(self, playlist_id: str) -> List[Dict[str, Any]]:
        """
        Importe une playlist Spotify complète.
        
        Args:
            playlist_id: Spotify playlist ID ou URL
    
        Returns:
            Liste de tracks importées
        """
        # Parse playlist ID from URL if needed
        if "spotify.com" in playlist_id:
            # Extract ID from URL
            parts = playlist_id.split("/")
            if "playlist" in parts:
                idx = parts.index("playlist")
                playlist_id = parts[idx + 1].split("?")[0]
        
        results = self.client.playlist_items(playlist_id, additional_types=["track"])
        
        tracks = []
        for item in results.get("items", []):
            track_item = item.get("track")
            if track_item and track_item.get("type") == "track":
                tracks.append(self._parse_track(track_item))
        
        # Enrich with audio features
        if tracks:
            tracks = self.get_audio_features_for_tracks(tracks)
        
        return tracks
    
    def get_genres(self) -> List[str]:
        """Retourne la liste des genres disponibles sur Spotify."""
        return self.client.recommendation_genre_seeds().get("genres", [])
    
    def export_to_engine_format(self, tracks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Convertit des tracks Spotify au format RecoMuse engine.
        
        Args:
            tracks: Liste de tracks depuis Spotify
        
        Returns:
            Liste au format {id, title, artist, genre, mood, tempo, duration_sec, tags, features}
        """
        engine_tracks = []
        
        for track in tracks:
            features = track.get("features", {})
            
            engine_track = {
                "id": track.get("id", f"spotify_{track.get('spotify_id', 'unknown')}"),
                "title": track.get("title", "Unknown"),
                "artist": track.get("artist", "Unknown"),
                "genre": track.get("genre", []),
                "mood": track.get("mood", []),
                "tempo": track.get("tempo", 120),
                "duration_sec": track.get("duration_sec", 180),
                "tags": track.get("tags", []),
                "features": {
                    "danceability": features.get("danceability", 0.5),
                    "energy": features.get("energy", 0.5),
                    "valence": features.get("valence", 0.5),
                    "acousticness": features.get("acousticness", 0.5),
                }
            }
            engine_tracks.append(engine_track)
        
        return engine_tracks
    
    def save_to_json(self, tracks: List[Dict[str, Any]], output_path: str) -> str:
        """Sauvegarde les tracks en JSON."""
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(tracks, f, indent=2, ensure_ascii=False)
        return output_path


# --- Demo / Test ---
if __name__ == "__main__":
    print("🎵 RecoMuse Spotify Connector")
    print("=" * 50)
    
    if not SPOTIPY_AVAILABLE:
        print("❌ spotipy non installé")
        print("   pip install spotipy")
        sys.exit(1)
    
    client_id = os.environ.get("SPOTIPY_CLIENT_ID")
    client_secret = os.environ.get("SPOTIPY_CLIENT_SECRET")
    
    if not client_id or not client_secret:
        print("⚠️  Variables d'environnement non définies:")
        print("   export SPOTIPY_CLIENT_ID='xxx'")
        print("   export SPOTIPY_CLIENT_SECRET='xxx'")
        print()
        print("   Crée une app sur https://developer.spotify.com/dashboard")
        print()
        
        # Test avec les variables si elles existent
        print("📋 Genres Spotify disponibles:")
        try:
            conn = SpotifyConnector(client_id="test", client_secret="test")
            # Won't work but shows genres
            genres = conn.get_genres()
            print(f"   {', '.join(genres[:10])}...")
        except:
            print("   (需要有credentials)")
    else:
        print(f"✅ Client ID configured: {client_id[:10]}...")
        print()
        
        conn = SpotifyConnector()
        result = conn.test_connection()
        
        if result["status"] == "ok":
            print(f"✅ Connecté en tant que: {result['user']}")
            print()
            
            # Demo search
            print("🔍 Recherche 'synthwave':")
            tracks = conn.search_tracks("synthwave", limit=3)
            for t in tracks:
                print(f"   🎵 {t['title']} — {t['artist']}")
            
            print()
            print("🎧 Genres disponibles:")
            genres = conn.get_genres()
            print(f"   {', '.join(genres[:15])}")
        else:
            print(f"❌ Erreur: {result['message']}")
