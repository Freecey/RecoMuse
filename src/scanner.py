"""
scanner.py — RecoMuse Music Scanner

Scan un dossier de musique, lit les metadata audio (MP3, FLAC, WAV, OGG, M4A)
et construit un catalogue structuré.

Dépendances : mutagen, pillow (pour cover art extraction optionnelle)
"""

import json
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict

try:
    from mutagen import File as MutagenFile
    from mutagen.mp3 import MP3
    from mutagen.flac import FLAC
    from mutagen.oggvorbis import OggVorbis
    MUTAGEN_AVAILABLE = True
except ImportError:
    MUTAGEN_AVAILABLE = False

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


SUPPORTED_FORMATS = {".mp3", ".flac", ".wav", ".ogg", ".m4a", ".aac"}


@dataclass
class AudioMetadata:
    """Metadata extraites d'un fichier audio."""
    file_path: str
    file_name: str
    format: str
    title: str
    artist: str
    album: str
    genre: List[str]
    year: Optional[int]
    track_number: Optional[int]
    duration_sec: float
    bitrate: Optional[int]
    sample_rate: Optional[int]
    bpm: Optional[float]
    comments: str
    cover_path: Optional[str]  # Chemin vers la cover extraite
    
    # Features audio approximatives (extraites des tags si dispo)
    mood: List[str]
    tags: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
    
    def to_track_dict(self) -> Dict[str, Any]:
        """Convertit en format compatible avec RecommendationEngine."""
        return {
            "id": f"local_{hash(self.file_path) % 100000:05d}",
            "title": self.title or Path(self.file_path).stem,
            "artist": self.artist or "Unknown Artist",
            "genre": self.genre if self.genre else ["unknown"],
            "mood": self.mood,
            "tempo": int(self.bpm) if self.bpm else 120,
            "duration_sec": int(self.duration_sec),
            "tags": self.tags,
            "features": {
                "danceability": 0.5,  # À améliorer avec analyse audio
                "energy": 0.5,
                "valence": 0.5,
                "acousticness": 0.5
            }
        }


class MusicScanner:
    """Scanne un dossier et extrait les metadata de tous les fichiers audio."""
    
    def __init__(self, cover_output_dir: Optional[str] = None):
        self.cover_output_dir = cover_output_dir or "./covers"
        self.scanned_files: List[AudioMetadata] = []
        self.errors: List[Dict[str, str]] = []
    
    def scan_directory(self, directory: str, recursive: bool = True) -> int:
        """
        Scan toutes les musique d'un dossier.
        
        Args:
            directory: Chemin vers le dossier à scanner
            recursive: Si True, scan aussi les sous-dossiers
        
        Returns:
            Nombre de fichiers audio trouvés
        """
        self.scanned_files = []
        self.errors = []
        
        path = Path(directory)
        if not path.exists():
            raise ValueError(f"Dossier introuvable: {directory}")
        
        pattern = "**/*" if recursive else "*"
        
        for file_path in path.glob(pattern):
            if file_path.is_file() and file_path.suffix.lower() in SUPPORTED_FORMATS:
                metadata = self._extract_metadata(file_path)
                if metadata:
                    self.scanned_files.append(metadata)
                else:
                    self.errors.append({
                        "file": str(file_path),
                        "error": "Échec de l'extraction des metadata"
                    })
        
        return len(self.scanned_files)
    
    def _extract_metadata(self, file_path: Path) -> Optional[AudioMetadata]:
        """Extrait les metadata d'un fichier audio."""
        if not MUTAGEN_AVAILABLE:
            return self._basic_metadata(file_path)
        
        try:
            audio = MutagenFile(file_path)
            
            if audio is None:
                return self._basic_metadata(file_path)
            
            # Duration
            duration = getattr(audio.info, "length", 0)
            
            # Tags
            tags = audio.tags if audio.tags else {}
            
            # Champs de base
            title = self._get_tag(tags, "title") or file_path.stem
            artist = self._get_tag(tags, "artist") or "Unknown Artist"
            album = self._get_tag(tags, "album") or ""
            year_str = self._get_tag(tags, "date") or self._get_tag(tags, "year") or ""
            year = int(year_str[:4]) if year_str else None
            
            # Genre (peut être une liste ou une string)
            genre_raw = tags.get("genre", tags.get("GENRE", []))
            if isinstance(genre_raw, list):
                genre = [str(g) for g in genre_raw]
            elif genre_raw:
                genre = [str(genre_raw)]
            else:
                genre = []
            
            # Track number
            track_raw = tags.get("tracknumber", tags.get("TRACKNUMBER", ""))
            if track_raw:
                try:
                    track_number = int(str(track_raw).split("/")[0])
                except:
                    track_number = None
            else:
                track_number = None
            
            # BPM
            bpm_raw = tags.get("bpm", tags.get("TBPM", ""))
            try:
                bpm = float(bpm_raw) if bpm_raw else None
            except:
                bpm = None
            
            # Comments
            comments = self._get_tag(tags, "comment") or self._get_tag(tags, "comments") or ""
            
            # Mood & custom tags (on utilise les tags libres si dispo)
            mood = []
            custom_tags = []
            
            for key in tags.keys():
                if key.lower() in ("mood", "MOOD"):
                    val = tags[key]
                    if isinstance(val, list):
                        mood.extend([str(v) for v in val])
                    else:
                        mood.append(str(val))
                elif key.lower() not in ("title", "artist", "album", "genre", "date", "year", "tracknumber", "bpm", "comment", "comments", "genre"):
                    # Autres tags = custom tags
                    val = tags[key]
                    if isinstance(val, list):
                        custom_tags.extend([str(v) for v in val])
                    else:
                        custom_tags.append(str(val))
            
            # Cover art extraction
            cover_path = self._extract_cover(tags, file_path.stem)
            
            # Format
            fmt = file_path.suffix.lower()[1:]
            
            # Bitrate / sample rate
            bitrate = getattr(audio.info, "bitrate", None)
            sample_rate = getattr(audio.info, "sample_rate", None)
            
            return AudioMetadata(
                file_path=str(file_path),
                file_name=file_path.name,
                format=fmt,
                title=title,
                artist=artist,
                album=album,
                genre=genre,
                year=year,
                track_number=track_number,
                duration_sec=duration,
                bitrate=bitrate,
                sample_rate=sample_rate,
                bpm=bpm,
                comments=comments,
                cover_path=cover_path,
                mood=mood,
                tags=custom_tags
            )
            
        except Exception as e:
            return self._basic_metadata(file_path)
    
    def _get_tag(self, tags, key: str):
        """Extrait un tag de manière safe."""
        # Mutagen keys are lowercase
        key_lower = key.lower()
        for k in tags.keys():
            if k.lower() == key_lower:
                val = tags[k]
                if isinstance(val, list) and len(val) > 0:
                    return str(val[0])
                elif val:
                    return str(val)
        return None
    
    def _basic_metadata(self, file_path: Path) -> AudioMetadata:
        """Fallback si mutagen n'est pas disponible."""
        import mimetypes
        fmt = file_path.suffix.lower()[1:]
        return AudioMetadata(
            file_path=str(file_path),
            file_name=file_path.name,
            format=fmt,
            title=file_path.stem,
            artist="Unknown Artist",
            album="",
            genre=[],
            year=None,
            track_number=None,
            duration_sec=0,
            bitrate=None,
            sample_rate=None,
            bpm=None,
            comments="",
            cover_path=None,
            mood=[],
            tags=[]
        )
    
    def _extract_cover(self, tags, base_name: str) -> Optional[str]:
        """Extrait la cover art si présente."""
        if not PIL_AVAILABLE:
            return None
        
        try:
            for key in tags.keys():
                if key.lower() in ("coverart", "cover art", "metadata block picture", "pictures"):
                    data = tags[key]
                    if isinstance(data, list) and len(data) > 0:
                        picture = data[0]
                    else:
                        picture = data
                    
                    if hasattr(picture, "data"):
                        # It's a Picture object
                        image_data = picture.data
                        ext = picture.ext or ".jpg"
                    elif isinstance(data, bytes):
                        image_data = data
                        ext = ".jpg"
                    else:
                        continue
                    
                    # Save cover
                    os.makedirs(self.cover_output_dir, exist_ok=True)
                    cover_path = os.path.join(self.cover_output_dir, f"{base_name}{ext}")
                    
                    with open(cover_path, "wb") as f:
                        f.write(image_data)
                    
                    return cover_path
        except Exception:
            pass
        
        return None
    
    def export_catalog(self, output_path: str) -> str:
        """Exporte le catalogue en JSON."""
        catalog = [track.to_dict() for track in self.scanned_files]
        
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(catalog, f, indent=2, ensure_ascii=False)
        
        return output_path
    
    def export_for_engine(self, output_path: str) -> str:
        """Exporte au format compatible avec RecommendationEngine."""
        tracks = [track.to_track_dict() for track in self.scanned_files]
        
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(tracks, f, indent=2, ensure_ascii=False)
        
        return output_path
    
    def summary(self) -> Dict[str, Any]:
        """Résumé du scan."""
        if not self.scanned_files:
            return {"total": 0, "formats": {}, "errors": len(self.errors)}
        
        formats = {}
        total_duration = 0
        artists = set()
        albums = set()
        
        for track in self.scanned_files:
            fmt = track.format
            formats[fmt] = formats.get(fmt, 0) + 1
            total_duration += track.duration_sec
            if track.artist:
                artists.add(track.artist)
            if track.album:
                albums.add(track.album)
        
        return {
            "total": len(self.scanned_files),
            "formats": formats,
            "total_duration_h": round(total_duration / 3600, 1),
            "unique_artists": len(artists),
            "unique_albums": len(albums),
            "errors": len(self.errors)
        }


# --- Demo ---
if __name__ == "__main__":
    print("🎵 RecoMuse Scanner")
    print("=" * 50)
    print(f"Mutagen disponible: {MUTAGEN_AVAILABLE}")
    print(f"PIL disponible: {PIL_AVAILABLE}")
    print(f"Formats supportés: {', '.join(SUPPORTED_FORMATS)}")
    print()
    
    # Test sur le dossier data du projet
    scanner = MusicScanner(cover_output_dir="./covers")
    project_data = Path(__file__).parent.parent / "data"
    
    if project_data.exists():
        count = scanner.scan_directory(str(project_data))
        print(f"📁 Scan de {project_data}: {count} fichiers trouvés")
        print()
        summary = scanner.summary()
        for k, v in summary.items():
            print(f"  {k}: {v}")
