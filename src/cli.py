#!/usr/bin/env python3
"""
cli.py — RecoMuse Command Line Interface

Interface CLI interactive pour RecoMuse avec Rich pour le formatting.

Usage:
    python -m src.cli scan <dossier>
    python -m src.cli catalog <fichier.json>
    python -m src.cli recommend <track_id> [--top K] [--method hybrid]
    python -m src.cli playlist <track_id> [--name "Nom"] [--top K]
    python -m src.cli interactive
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

# Rich imports
try:
    from rich.console import Console
    from rich.table import Table
    from rich.progress import Progress, SpinnerColumn, TextColumn
    from rich.panel import Panel
    from rich.tree import Tree
    from rich import print as rprint
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False

# RecoMuse modules
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from scanner import MusicScanner
from engine import RecommendationEngine


console = Console()


def cmd_scan(args):
    """Scan un dossier de musique."""
    scanner = MusicScanner(cover_output_dir="./covers")
    
    with console.status(f"[bold blue]Scanning {args.directory}..."):
        count = scanner.scan_directory(args.directory, recursive=args.recursive)
    
    console.print(f"\n[green]✓[/green] {count} fichiers audio trouvés")
    
    summary = scanner.summary()
    table = Table(title="📊 Résumé du Scan")
    table.add_column("Propriété", style="cyan")
    table.add_column("Valeur", style="green")
    
    for key, value in summary.items():
        if key != "formats":
            table.add_row(key, str(value))
    
    console.print(table)
    
    if summary.get("formats"):
        formats_table = Table(title="📁 Formats")
        formats_table.add_column("Format", style="yellow")
        formats_table.add_column("Count", style="magenta")
        for fmt, cnt in summary["formats"].items():
            formats_table.add_row(fmt, str(cnt))
        console.print(formats_table)
    
    # Export si demandé
    if args.export:
        output = scanner.export_catalog(args.export)
        console.print(f"[green]✓[/green] Catalogue exporté → {output}")
    
    if args.export_engine:
        output = scanner.export_for_engine(args.export_engine)
        console.print(f"[green]✓[/green] Export engine → {output}")


def cmd_catalog(args):
    """Affiche et gère un catalogue JSON."""
    with open(args.catalog, "r", encoding="utf-8") as f:
        catalog = json.load(f)
    
    console.print(f"\n[bold blue]📚 Catalogue:[/bold blue] {args.catalog}")
    console.print(f"[dim]Total: {len(catalog)} tracks[/dim]\n")
    
    if args.list:
        table = Table(title="🎵 Tracks")
        table.add_column("#", style="dim", width=4)
        table.add_column("Title", style="cyan")
        table.add_column("Artist", style="magenta")
        table.add_column("Genre", style="yellow")
        table.add_column("Duration", style="green")
        
        for i, track in enumerate(catalog[:args.list], 1):
            duration = track.get("duration_sec", 0)
            mins = int(duration // 60)
            secs = int(duration % 60)
            table.add_row(
                str(i),
                track.get("title", "Unknown")[:30],
                track.get("artist", "Unknown")[:20],
                ", ".join(track.get("genre", [])[:2]),
                f"{mins}:{secs:02d}"
            )
        
        console.print(table)
    
    # Statistiques
    genres_count = {}
    artists_count = {}
    total_duration = 0
    
    for track in catalog:
        for g in track.get("genre", []):
            genres_count[g] = genres_count.get(g, 0) + 1
        artist = track.get("artist", "Unknown")
        artists_count[artist] = artists_count.get(artist, 0) + 1
        total_duration += track.get("duration_sec", 0)
    
    console.print(f"\n⏱️  Durée totale: {int(total_duration // 60)} min")
    
    if args.genres:
        genres_table = Table(title="🎸 Genres")
        genres_table.add_column("Genre", style="cyan")
        genres_table.add_column("Count", style="magenta")
        for g, cnt in sorted(genres_count.items(), key=lambda x: -x[1])[:10]:
            genres_table.add_row(g, str(cnt))
        console.print(genres_table)


def cmd_recommend(args):
    """Génère des recommandations."""
    # Charge le catalogue
    if args.catalog:
        engine = RecommendationEngine()
        engine.load_tracks(args.catalog)
    elif Path("data/sample_tracks.json").exists():
        engine = RecommendationEngine()
        engine.load_tracks("data/sample_tracks.json")
    else:
        console.print("[red]Aucun catalogue trouvé. Utilise --catalog[/red]")
        return
    
    # Vérifie que la track existe
    if args.track_id not in engine.tracks:
        console.print(f"[red]Track '{args.track_id}' non trouvée[/red]")
        console.print(f"[dim]Tracks disponibles: {', '.join(engine.track_ids[:10])}...[/dim]")
        return
    
    track = engine.get_track(args.track_id)
    console.print(f"\n[bold cyan]🎯 Recommandations basées sur:[/bold cyan]")
    console.print(f"   [yellow]{track.title}[/yellow] — {track.artist}\n")
    
    recs = engine.recommend(args.track_id, top_k=args.top, method=args.method)
    
    table = Table(title=f"📡 Méthode: {args.method}")
    table.add_column("#", style="dim", width=3)
    table.add_column("Title", style="cyan")
    table.add_column("Artist", style="magenta")
    table.add_column("Score", style="green")
    table.add_column("Reason", style="yellow")
    
    for i, rec in enumerate(recs, 1):
        bar = "█" * int(rec.score * 10) + "░" * (10 - int(rec.score * 10))
        table.add_row(
            str(i),
            rec.title[:25],
            rec.artist[:20],
            f"[green]{rec.score:.3f}[/green] {bar}",
            rec.reason
        )
    
    console.print(table)


def cmd_playlist(args):
    """Génère une playlist recommandée."""
    if args.catalog:
        engine = RecommendationEngine()
        engine.load_tracks(args.catalog)
    elif Path("data/sample_tracks.json").exists():
        engine = RecommendationEngine()
        engine.load_tracks("data/sample_tracks.json")
    else:
        console.print("[red]Aucun catalogue[/red]")
        return
    
    if args.track_id not in engine.tracks:
        console.print(f"[red]Track '{args.track_id}' non trouvée[/red]")
        return
    
    playlist = engine.recommend_playlist(
        args.track_id,
        playlist_name=args.name,
        top_k=args.top,
        method=args.method
    )
    
    console.print(f"\n[bold green]🎵 {playlist.name}[/bold green]\n")
    console.print(playlist.summary())
    
    if args.export:
        with open(args.export, "w", encoding="utf-8") as f:
            json.dump(playlist.to_dict(), f, indent=2, ensure_ascii=False)
        console.print(f"\n[green]✓[/green] Playlist exportée → {args.export}")


def cmd_interactive(args):
    """Mode interactif."""
    from rich.prompt import Prompt, Confirm
    
    console.print(Panel.fit(
        "[bold cyan]🎵 RecoMuse Interactive Mode[/bold cyan]\n"
        "Tape 'help' pour les commandes, 'quit' pour quitter",
        border_style="blue"
    ))
    
    engine = None
    scanner = None
    
    while True:
        try:
            cmd = Prompt.ask("\n[bold blue>[/bold blue] ")
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Au revoir ![/dim]")
            break
        
        if not cmd.strip():
            continue
        
        cmd_lower = cmd.strip().lower()
        
        if cmd_lower in ("quit", "exit", "q"):
            console.print("[dim]Au revoir ![/dim]")
            break
        
        elif cmd_lower == "help":
            console.print("""
[bold cyan]Commandes disponibles:[/bold cyan]

  [yellow]scan <dossier>[/yellow]       Scanner un dossier de musique
  [yellow]load <fichier.json>[/yellow]  Charger un catalogue
  [yellow]genres[/yellow]               Lister les genres du catalogue
  [yellow]artists[/yellow]              Lister les artistes
  [yellow]tracks[/yellow]                Lister les tracks
  [yellow]rec <track_id> [top_k][/yellow]  Recommandations
  [yellow]playlist <track_id>[/yellow]  Générer une playlist
  [yellow]stats[/yellow]                Statistiques du catalogue
  [yellow]quit[/yellow]                Quitter
""")

        elif cmd_lower.startswith("scan "):
            folder = cmd[5:].strip()
            scanner = MusicScanner()
            with console.status(f"[blue]Scanning {folder}..."):
                count = scanner.scan_directory(folder)
            console.print(f"[green]✓[/green] {count} tracks")
            summary = scanner.summary()
            console.print(f"   📁 {summary['total_duration_h']}h de musique, {summary['unique_artists']} artistes")

        elif cmd_lower.startswith("load "):
            filepath = cmd[5:].strip()
            engine = RecommendationEngine()
            engine.load_tracks(filepath)
            console.print(f"[green]✓[/green] Catalogue chargé: {engine.stats()['total_tracks']} tracks")

        elif cmd_lower == "genres" and engine:
            genres = engine.list_genres()
            console.print(f"[cyan]Genres ({len(genres)}):[/cyan] {', '.join(genres[:20])}")

        elif cmd_lower == "stats" and engine:
            s = engine.stats()
            console.print(f"📊 {s['total_tracks']} tracks, {s['genres']} genres")

        elif cmd_lower == "tracks" and engine:
            table = Table()
            table.add_column("ID", style="dim")
            table.add_column("Title", style="cyan")
            table.add_column("Artist", style="magenta")
            for tid in engine.track_ids[:15]:
                t = engine.get_track(tid)
                table.add_row(tid, t.title[:30], t.artist[:20])
            console.print(table)

        elif cmd_lower.startswith("rec ") and engine:
            parts = cmd[4:].split()
            tid = parts[0] if parts else ""
            top_k = int(parts[1]) if len(parts) > 1 else 5
            
            if tid not in engine.tracks:
                console.print(f"[red]Track '{tid}' non trouvée[/red]")
                continue
            
            recs = engine.recommend(tid, top_k=top_k)
            console.print(f"\n[cyan]Top {top_k} pour '{engine.get_track(tid).title}':[/cyan]")
            for rec in recs:
                console.print(f"  [{rec.score:.2f}] {rec.title} — {rec.artist}")

        elif cmd_lower.startswith("playlist ") and engine:
            tid = cmd[9:].strip()
            if tid not in engine.tracks:
                console.print(f"[red]Track non trouvée[/red]")
                continue
            
            pl = engine.recommend_playlist(tid, top_k=8)
            console.print(f"\n[green]{pl.name}[/green]")
            console.print(pl.summary())

        elif engine is None and not cmd_lower.startswith(("scan", "load", "help", "quit")):
            console.print("[yellow]Charge d'abord un catalogue: load <fichier>[/yellow]")


def main():
    parser = argparse.ArgumentParser(
        description="🎵 RecoMuse — Mini Moteur de Recommandation Musicale",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Commandes")
    
    # scan
    scan_parser = subparsers.add_parser("scan", help="Scanner un dossier de musique")
    scan_parser.add_argument("directory", help="Dossier à scanner")
    scan_parser.add_argument("--recursive", "-r", action="store_true", default=True)
    scan_parser.add_argument("--export", "-e", help="Export JSON du catalogue")
    scan_parser.add_argument("--export-engine", help="Export compatible engine")
    
    # catalog
    cat_parser = subparsers.add_parser("catalog", help="Afficher un catalogue")
    cat_parser.add_argument("catalog", help="Fichier JSON du catalogue")
    cat_parser.add_argument("--list", "-l", type=int, help="Lister N tracks")
    cat_parser.add_argument("--genres", "-g", action="store_true", help="Stats genres")
    
    # recommend
    rec_parser = subparsers.add_parser("recommend", help="Recommandations")
    rec_parser.add_argument("track_id", help="ID de la track de référence")
    rec_parser.add_argument("--catalog", "-c", help="Catalogue à utiliser")
    rec_parser.add_argument("--top", "-k", type=int, default=5, help="Nombre de résultats")
    rec_parser.add_argument("--method", "-m", default="hybrid", 
                           choices=["content", "collab", "hybrid"])
    
    # playlist
    pl_parser = subparsers.add_parser("playlist", help="Générer une playlist")
    pl_parser.add_argument("track_id", help="ID de la track de référence")
    pl_parser.add_argument("--catalog", "-c", help="Catalogue")
    pl_parser.add_argument("--name", "-n", default="RecoMuse Playlist")
    pl_parser.add_argument("--top", "-k", type=int, default=10)
    pl_parser.add_argument("--method", "-m", default="hybrid")
    pl_parser.add_argument("--export", "-e", help="Exporter la playlist")
    
    # interactive
    subparsers.add_parser("interactive", aliases=["i"], help="Mode interactif")
    
    args = parser.parse_args()
    
    if not RICH_AVAILABLE:
        console = None
    
    if args.command == "scan":
        cmd_scan(args)
    elif args.command == "catalog":
        cmd_catalog(args)
    elif args.command == "recommend":
        cmd_recommend(args)
    elif args.command == "playlist":
        cmd_playlist(args)
    elif args.command in ("interactive", "i"):
        cmd_interactive(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
