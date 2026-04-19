"""
distribution_analyzer.py — RecoMuse Distribution Analyzer

Analyse la qualité des métadonnées musicales en vue de la distribution
Spotify/YouTube/Apple Music.

Fonctionnalités :
- Vérifie la complétude des métadonnées (titre, artiste, album, genre, etc.)
- Suggère les genres Spotify optimaux
- Vérifie les artworks (taille, format)
- Génère des playlists optimisées pour la distribution
- Score de "readiness" pour chaque plateforme

Contexte : Cey distribue sa musique AI sur YouTube/Spotify.
"""

import os
import json
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

# Rich pour le formatting
try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    RICH_AVAILABLE = True
    console = Console()
except ImportError:
    RICH_AVAILABLE = False


# Tags Spotify/US pour chaque genre
SPOTIFY_GENRES = [
    "acoustic", "afrobeat", "alt-rock", "alternative", "ambient", 
    "anime", "black-metal", "bluegrass", "blues", "bossanova", 
    "brazil", "breakbeat", "british", "cantopop", "chicago-house", 
    "children", "chill", "classical", "club", "comedy", "country", 
    "dance", "dancehall", "death-metal", "deep-house", "detroit-techno", 
    "disco", "disney", "drum-and-bass", "dub", "dubstep", "edm", 
    "electro", "electronic", "emo", "folk", "forro", "french", 
    "funk", "garage", "german", "gospel", "goth", "grindcore", 
    "groove", "grunge", "guitar", "happy", "hard-rock", "hardcore", 
    "hardstyle", "heavy-metal", "hip-hop", "holidays", "honky-tonk", 
    "house", "idm", "indian", "indie", "indie-pop", "industrial", 
    "iranian", "j-dance", "j-idol", "j-pop", "j-rock", "jazz", 
    "k-pop", "kids", "latin", "latino", "malay", "mandopop", 
    "metal", "metal-misc", "metalcore", "minimal-techno", "movies", 
    "mpb", "new-age", "new-release", "opera", "pagode", "party", 
    "philippines-opm", "piano", "pop", "pop-film", "post-dubstep", 
    "power-pop", "progressive-house", "psych-rock", "punk", "punk-rock", 
    "r-n-b", "rainy-day", "reggae", "retro", "rock", "rock-n-roll", 
    "rockabilly", "romance", "sad", "salsa", "samba", "sertanejo", 
    "show-tunes", "singer-songwriter", "ska", "sleep", "songwriter", 
    "soul", "soundtracks", "spanish", "study", "summer", "swedish", 
    "synth-pop", "tango", "techno", "trance", "trip-hop", "turkish", 
    "work-out", "world-music"
]

# Tailles minimales pour les artworks par plateforme
ARTWORK_REQUIREMENTS = {
    "spotify": {"min_size": (640, 640), "format": ["JPEG", "PNG"], "max_mb": 4},
    "apple_music": {"min_size": (1400, 1400), "format": ["JPEG", "PNG"], "max_mb": 4},
    "youtube": {"min_size": (800, 800), "format": ["JPEG", "PNG"], "max_mb": 4},
    "amazon": {"min_size": (1400, 1400), "format": ["JPEG"], "max_mb": 4},
}

# Tags essentiels par plateforme
REQUIRED_TAGS = {
    "all": ["title", "artist", "genre"],
    "spotify": ["title", "artist", "album", "genre", "release_date", "artwork"],
    "youtube": ["title", "artist", "description", "artwork"],
    "apple_music": ["title", "artist", "album", "genre", "release_date", "artwork", "composer"],
}


@dataclass
class TrackAnalysis:
    """Résultat de l'analyse d'une track."""
    file_path: str
    title: str
    artist: str
    album: str
    genre: List[str]
    year: Optional[int]
    duration_sec: float
    artwork: Optional[str]  # Path to artwork
    artwork_size: Optional[Tuple[int, int]]
    
    # Scores
    completeness_score: float = 0.0  # 0-100
    spotify_readiness: float = 0.0   # 0-100
    youtube_readiness: float = 0.0    # 0-100
    apple_readiness: float = 0.0      # 0-100
    
    # Issues
    missing_tags: List[str] = field(default_factory=list)
    artwork_issues: List[str] = field(default_factory=list)
    genre_suggestions: List[str] = field(default_factory=list)
    
    # Recommendations
    recommendations: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "file": self.file_path,
            "title": self.title,
            "artist": self.artist,
            "album": self.album,
            "completeness_score": self.completeness_score,
            "spotify_readiness": self.spotify_readiness,
            "youtube_readiness": self.youtube_readiness,
            "apple_readiness": self.apple_readiness,
            "missing_tags": self.missing_tags,
            "artwork_issues": self.artwork_issues,
            "genre_suggestions": self.genre_suggestions,
            "recommendations": self.recommendations,
        }


class DistributionAnalyzer:
    """
    Analyse un catalogue musical pour la distribution multi-plateforme.
    
    Vérifie :
    - Complétude des métadonnées
    - Validité des artworks
    - Readiness pour Spotify, YouTube, Apple Music
    - Suggestions d'amélioration
    """
    
    def __init__(self):
        self.tracks: List[TrackAnalysis] = []
        self.catalog: List[Dict] = []
    
    def load_from_scanner(self, scanner_output: List[Dict]) -> int:
        """Charge les données depuis le scanner RecoMuse."""
        self.catalog = scanner_output
        self.tracks = []
        
        for item in scanner_output:
            analysis = self._analyze_track(item)
            self.tracks.append(analysis)
        
        return len(self.tracks)
    
    def load_from_json(self, json_path: str) -> int:
        """Charge les données depuis un fichier JSON."""
        with open(json_path, "r", encoding="utf-8") as f:
            self.catalog = json.load(f)
        
        self.tracks = []
        for item in self.catalog:
            analysis = self._analyze_track(item)
            self.tracks.append(analysis)
        
        return len(self.tracks)
    
    def _analyze_track(self, track_data: Dict) -> TrackAnalysis:
        """Analyse une track individuelle."""
        file_path = track_data.get("file_path", track_data.get("id", "unknown"))
        title = track_data.get("title", "")
        artist = track_data.get("artist", "")
        album = track_data.get("album", "")
        genre = track_data.get("genre", [])
        year = track_data.get("year")
        duration = track_data.get("duration_sec", 0)
        artwork_path = track_data.get("cover_path")
        
        missing_tags = []
        artwork_issues = []
        genre_suggestions = []
        recommendations = []
        
        # Check missing tags
        if not title or title == "Unknown":
            missing_tags.append("title")
        if not artist or artist == "Unknown":
            missing_tags.append("artist")
        if not album:
            missing_tags.append("album")
        if not genre:
            missing_tags.append("genre")
        if not year:
            missing_tags.append("release_date")
        
        # Analyze artwork
        artwork_size = None
        if artwork_path and Path(artwork_path).exists():
            if PIL_AVAILABLE:
                try:
                    with Image.open(artwork_path) as img:
                        artwork_size = img.size
                        w, h = artwork_size
                        
                        if w < 640 or h < 640:
                            artwork_issues.append(
                                f"Artwork trop petit ({w}x{h}). Minimum 640x640 recommandé"
                            )
                        if img.format not in ["JPEG", "PNG"]:
                            artwork_issues.append(
                                f"Format {img.format} non optimal. JPEG ou PNG recommandé"
                            )
                except Exception as e:
                    artwork_issues.append(f"Impossible de lire l'artwork: {e}")
        else:
            artwork_issues.append("Pas d'artwork — requis pour toutes les plateformes")
        
        # Genre suggestions
        if genre:
            valid_genres = [g for g in genre if g.lower() in SPOTIFY_GENRES]
            if not valid_genres:
                # Suggest closest Spotify genres
                suggestions = self._suggest_spotify_genres(genre)
                genre_suggestions.extend(suggestions)
        else:
            genre_suggestions.append("Genre manquant — définit le genre principal")
        
        # Calculate completeness score
        total_fields = 7  # title, artist, album, genre, year, duration, artwork
        filled_fields = sum([
            bool(title and title != "Unknown"),
            bool(artist and artist != "Unknown"),
            bool(album),
            bool(genre),
            bool(year),
            duration > 0,
            bool(artwork_path),
        ])
        completeness_score = (filled_fields / total_fields) * 100
        
        # Calculate platform readiness
        spotify_readiness = self._calc_spotify_readiness(
            completeness_score, missing_tags, artwork_issues
        )
        youtube_readiness = self._calc_youtube_readiness(
            completeness_score, missing_tags, artwork_issues
        )
        apple_readiness = self._calc_apple_readiness(
            completeness_score, missing_tags, artwork_issues
        )
        
        # Generate recommendations
        if completeness_score < 50:
            recommendations.append("⚠️ Métadonnées incomplètes — à corriger en priorité")
        if artwork_issues:
            recommendations.append("🖼️ Artwork à corriger avant distribution")
        if not genre_suggestions and not genre:
            recommendations.append("🎸 Ajouter au moins un genre Spotify valide")
        
        return TrackAnalysis(
            file_path=file_path,
            title=title or "Unknown",
            artist=artist or "Unknown",
            album=album or "",
            genre=genre,
            year=year,
            duration_sec=duration,
            artwork=artwork_path,
            artwork_size=artwork_size,
            completeness_score=completeness_score,
            spotify_readiness=spotify_readiness,
            youtube_readiness=youtube_readiness,
            apple_readiness=apple_readiness,
            missing_tags=missing_tags,
            artwork_issues=artwork_issues,
            genre_suggestions=genre_suggestions,
            recommendations=recommendations,
        )
    
    def _calc_spotify_readiness(
        self, completeness: float, missing: List[str], artwork: List[str]
    ) -> float:
        """Calcule le score de readiness pour Spotify."""
        score = completeness
        
        if "title" in missing or "artist" in missing:
            score -= 30
        if "album" in missing:
            score -= 10
        if "genre" in missing:
            score -= 15
        if "release_date" in missing:
            score -= 15
        if artwork:
            score -= 20
        
        return max(0, min(100, score))
    
    def _calc_youtube_readiness(
        self, completeness: float, missing: List[str], artwork: List[str]
    ) -> float:
        """Calcule le score de readiness pour YouTube."""
        score = completeness
        
        if "title" in missing:
            score -= 40
        if "artist" in missing:
            score -= 30
        if artwork:
            score -= 20
        
        return max(0, min(100, score))
    
    def _calc_apple_readiness(
        self, completeness: float, missing: List[str], artwork: List[str]
    ) -> float:
        """Calcule le score de readiness pour Apple Music."""
        score = completeness
        
        if "title" in missing or "artist" in missing:
            score -= 25
        if "album" in missing:
            score -= 15
        if "genre" in missing:
            score -= 15
        if "release_date" in missing:
            score -= 20
        if "composer" in missing:
            score -= 5  # Not critical
        if artwork:
            score -= 20
        
        return max(0, min(100, score))
    
    def _suggest_spotify_genres(self, genres: List[str]) -> List[str]:
        """Suggère les genres Spotify les plus proches."""
        suggestions = []
        genre_lower = [g.lower() for g in genres]
        
        # Map genres to Spotify genres
        genre_map = {
            "synthwave": "synth-pop",
            "electronic": "electronic", 
            "edm": "edm",
            "techno": "techno",
            "house": "house",
            "deep house": "deep-house",
            "ambient": "ambient",
            "chillout": "chill",
            "lo-fi": "sleep",
            "lofi": "sleep",
            "jazz": "jazz",
            "lo-unique": "singer-songwriter",
            "acoustic": "acoustic",
            "folk": "folk",
            "metal": "metal",
            "rock": "rock",
            "pop": "pop",
            "indie": "indie",
            "reggae": "reggae",
            "bossa nova": "bossa-nova",
            "hip hop": "hip-hop",
            "hip-hop": "hip-hop",
        }
        
        for g in genre_lower:
            if g in genre_map:
                suggestions.append(genre_map[g])
        
        # Remove duplicates while preserving order
        seen = set()
        unique = []
        for s in suggestions:
            if s not in seen:
                seen.add(s)
                unique.append(s)
        
        return unique[:3]
    
    def summary(self) -> Dict[str, Any]:
        """Résumé global du catalogue."""
        if not self.tracks:
            return {}
        
        total = len(self.tracks)
        avg_completeness = sum(t.completeness_score for t in self.tracks) / total
        avg_spotify = sum(t.spotify_readiness for t in self.tracks) / total
        avg_youtube = sum(t.youtube_readiness for t in self.tracks) / total
        avg_apple = sum(t.apple_readiness for t in self.tracks) / total
        
        issues_count = sum(len(t.missing_tags) + len(t.artwork_issues) for t in self.tracks)
        
        return {
            "total_tracks": total,
            "avg_completeness": avg_completeness,
            "avg_spotify_readiness": avg_spotify,
            "avg_youtube_readiness": avg_youtube,
            "avg_apple_readiness": avg_apple,
            "total_issues": issues_count,
            "ready_for_spotify": sum(1 for t in self.tracks if t.spotify_readiness >= 80),
            "ready_for_youtube": sum(1 for t in self.tracks if t.youtube_readiness >= 80),
            "ready_for_apple": sum(1 for t in self.tracks if t.apple_readiness >= 80),
        }
    
    def get_issues_report(self) -> List[Dict[str, Any]]:
        """Génère un rapport de tous les problèmes."""
        issues = []
        
        for track in self.tracks:
            if track.missing_tags:
                issues.append({
                    "file": Path(track.file_path).name,
                    "type": "missing_tags",
                    "details": track.missing_tags,
                    "severity": "high" if len(track.missing_tags) >= 3 else "medium"
                })
            
            if track.artwork_issues:
                issues.append({
                    "file": Path(track.file_path).name,
                    "type": "artwork",
                    "details": track.artwork_issues,
                    "severity": "high"
                })
            
            if track.genre_suggestions:
                issues.append({
                    "file": Path(track.file_path).name,
                    "type": "genre_suggestions",
                    "details": track.genre_suggestions,
                    "severity": "low"
                })
        
        return issues
    
    def export_report(self, output_path: str) -> str:
        """Exporte le rapport complet en JSON."""
        report = {
            "summary": self.summary(),
            "issues": self.get_issues_report(),
            "tracks": [t.to_dict() for t in self.tracks],
        }
        
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        return output_path
    
    def print_summary(self) -> None:
        """Affiche un résumé formaté (Rich)."""
        if not RICH_AVAILABLE:
            print("Rich requis pour l'affichage")
            return
        
        summary = self.summary()
        
        # Panel principal
        panel = Panel.fit(
            f"[bold cyan]📊 Distribution Analysis Summary[/bold cyan]\n\n"
            f"Tracks analysées: {summary.get('total_tracks', 0)}\n"
            f"Problèmes détectés: {summary.get('total_issues', 0)}\n\n"
            f"[green]Prêtes pour Spotify:[/green] {summary.get('ready_for_spotify', 0)} "
            f"[dim]({summary.get('avg_spotify_readiness', 0):.0f}% avg)[/dim]\n"
            f"[red]Prêtes pour YouTube:[/red] {summary.get('ready_for_youtube', 0)} "
            f"[dim]({summary.get('avg_youtube_readiness', 0):.0f}% avg)[/dim]\n"
            f"[magenta]Prêtes pour Apple:[/magenta] {summary.get('ready_for_apple', 0)} "
            f"[dim]({summary.get('avg_apple_readiness', 0):.0f}% avg)[/dim]",
            border_style="blue"
        )
        console.print(panel)
        
        # Tableau des tracks avec problèmes
        if self.tracks:
            table = Table(title="⚠️ Tracks avec problèmes")
            table.add_column("Track", style="cyan")
            table.add_column("Artist", style="magenta")
            table.add_column("Completeness", style="yellow")
            table.add_column("Issues", style="red")
            
            for track in self.tracks[:15]:
                if track.missing_tags or track.artwork_issues:
                    issues = len(track.missing_tags) + len(track.artwork_issues)
                    score_color = "green" if track.completeness_score >= 80 else "yellow" if track.completeness_score >= 50 else "red"
                    table.add_row(
                        track.title[:25],
                        track.artist[:15],
                        f"[{score_color}]{track.completeness_score:.0f}%[/{score_color}]",
                        str(issues)
                    )
            
            if len(table.rows) > 0:
                console.print(table)


# --- Demo ---
if __name__ == "__main__":
    from pathlib import Path
    
    print("🎵 RecoMuse Distribution Analyzer")
    print("=" * 50)
    
    # Test sur le dataset de base
    analyzer = DistributionAnalyzer()
    
    # Load sample tracks
    sample_path = Path(__file__).parent.parent / "data" / "sample_tracks.json"
    
    if sample_path.exists():
        count = analyzer.load_from_json(str(sample_path))
        print(f"✅ {count} tracks analysées")
        print()
        analyzer.print_summary()
        print()
        
        # Export report
        report_path = Path(__file__).parent.parent / "distribution_report.json"
        analyzer.export_report(str(report_path))
        print(f"📄 Rapport exporté → {report_path}")
    else:
        print("Sample data non disponible — test avec analyzer seul")
