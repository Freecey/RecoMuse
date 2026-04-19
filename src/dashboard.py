"""
dashboard.py — RecoMuse Web Dashboard

Dashboard web léger pour visualiser le catalogue musical,
les recommandations et la distribution readiness.

Usage:
    python -m src.dashboard
    puis ouvrir http://localhost:5000
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Any, Optional

from flask import Flask, render_template, jsonify, request

# Import RecoMuse modules
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from engine import RecommendationEngine
from scanner import MusicScanner
from distribution_analyzer import DistributionAnalyzer

app = Flask(__name__, template_folder="templates")


# =============================================================================
# DATA MANAGEMENT
# =============================================================================

class DataManager:
    """Gère les données du dashboard."""
    
    def __init__(self):
        self.engine: Optional[RecommendationEngine] = None
        self.analyzer: Optional[DistributionAnalyzer] = None
        self.catalog_path: Optional[str] = None
        self.scan_results: List[Dict] = []
    
    def load_catalog(self, path: str) -> bool:
        """Charge un catalogue JSON."""
        try:
            self.catalog_path = path
            self.engine = RecommendationEngine()
            self.engine.load_tracks(path)
            
            # Also load into analyzer
            self.analyzer = DistributionAnalyzer()
            self.analyzer.load_from_json(path)
            
            return True
        except Exception as e:
            print(f"Error loading catalog: {e}")
            return False
    
    def scan_directory(self, directory: str) -> Dict[str, Any]:
        """Scan un répertoire de musique."""
        scanner = MusicScanner(cover_output_dir="./covers")
        count = scanner.scan_directory(directory)
        
        self.scan_results = [t.to_dict() for t in scanner.scanned_files]
        
        # Export for engine
        if self.scan_results:
            export_path = "./scanned_catalog.json"
            scanner.export_for_engine(export_path)
            self.load_catalog(export_path)
        
        return {
            "count": count,
            "summary": scanner.summary(),
            "results": self.scan_results[:5]  # First 5 for preview
        }
    
    def get_stats(self) -> Dict[str, Any]:
        """Retourne les statistiques."""
        if not self.engine:
            return {}
        return self.engine.stats()
    
    def get_genres(self) -> List[str]:
        """Liste les genres."""
        if not self.engine:
            return []
        return self.engine.list_genres()
    
    def get_tracks(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Liste les tracks."""
        if not self.engine:
            return []
        
        tracks = []
        for tid in self.engine.track_ids[:limit]:
            t = self.engine.get_track(tid)
            tracks.append({
                "id": t.id,
                "title": t.title,
                "artist": t.artist,
                "genre": t.genre[:2] if t.genre else [],
                "tempo": t.tempo,
                "duration_sec": t.duration_sec,
            })
        return tracks
    
    def get_recommendations(self, track_id: str, top_k: int = 8) -> List[Dict[str, Any]]:
        """Génère des recommandations."""
        if not self.engine or track_id not in self.engine.tracks:
            return []
        
        recs = self.engine.recommend(track_id, top_k=top_k)
        return [r.to_dict() for r in recs]
    
    def get_analysis_summary(self) -> Dict[str, Any]:
        """Résumé de l'analyse distribution."""
        if not self.analyzer:
            return {}
        return self.analyzer.summary()
    
    def get_issues_report(self) -> List[Dict[str, Any]]:
        """Rapport des problèmes."""
        if not self.analyzer:
            return []
        return self.analyzer.get_issues_report()


# Global data manager
dm = DataManager()

# Try to load default catalog
_default_catalog = Path(__file__).parent.parent / "data" / "sample_tracks.json"
if _default_catalog.exists():
    dm.load_catalog(str(_default_catalog))


# =============================================================================
# TEMPLATES (inline for simplicity)
# =============================================================================

# Minimal template for dashboard
INDEX_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>RecoMuse — Music Intelligence</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        
        :root {
            --bg: #0a0a0f;
            --surface: #12121a;
            --surface2: #1a1a25;
            --border: #2a2a3a;
            --text: #e0e0e8;
            --text-dim: #888;
            --accent: #7c5cff;
            --accent2: #ff6b9d;
            --green: #4ade80;
            --yellow: #fbbf24;
            --red: #f87171;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            background: var(--bg);
            color: var(--text);
            min-height: 100vh;
            line-height: 1.5;
        }
        
        /* Header */
        .header {
            background: var(--surface);
            border-bottom: 1px solid var(--border);
            padding: 1rem 2rem;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }
        
        .logo {
            font-size: 1.5rem;
            font-weight: 700;
            background: linear-gradient(135deg, var(--accent), var(--accent2));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        
        .logo span { font-size: 0.8rem; opacity: 0.6; }
        
        /* Nav */
        .nav {
            display: flex;
            gap: 0.5rem;
        }
        
        .nav a {
            color: var(--text-dim);
            text-decoration: none;
            padding: 0.5rem 1rem;
            border-radius: 6px;
            transition: all 0.2s;
        }
        
        .nav a:hover, .nav a.active {
            background: var(--surface2);
            color: var(--text);
        }
        
        /* Main */
        .main {
            max-width: 1400px;
            margin: 0 auto;
            padding: 2rem;
        }
        
        /* Cards */
        .card {
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 1.5rem;
            margin-bottom: 1.5rem;
        }
        
        .card-title {
            font-size: 0.75rem;
            text-transform: uppercase;
            letter-spacing: 0.1em;
            color: var(--text-dim);
            margin-bottom: 1rem;
        }
        
        /* Grid */
        .grid { display: grid; gap: 1.5rem; }
        .grid-2 { grid-template-columns: repeat(2, 1fr); }
        .grid-3 { grid-template-columns: repeat(3, 1fr); }
        .grid-4 { grid-template-columns: repeat(4, 1fr); }
        
        @media (max-width: 900px) {
            .grid-2, .grid-3, .grid-4 { grid-template-columns: 1fr; }
        }
        
        /* Stats */
        .stat {
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 1.25rem;
        }
        
        .stat-value {
            font-size: 2rem;
            font-weight: 700;
            color: var(--accent);
        }
        
        .stat-label {
            font-size: 0.8rem;
            color: var(--text-dim);
            margin-top: 0.25rem;
        }
        
        /* Table */
        .table {
            width: 100%;
            border-collapse: collapse;
        }
        
        .table th, .table td {
            text-align: left;
            padding: 0.75rem 1rem;
            border-bottom: 1px solid var(--border);
        }
        
        .table th {
            font-size: 0.7rem;
            text-transform: uppercase;
            letter-spacing: 0.1em;
            color: var(--text-dim);
        }
        
        .table tr:hover td { background: var(--surface2); }
        
        /* Track item */
        .track-item {
            display: flex;
            align-items: center;
            gap: 1rem;
            padding: 0.75rem;
            border-radius: 8px;
            cursor: pointer;
            transition: background 0.2s;
        }
        
        .track-item:hover { background: var(--surface2); }
        
        .track-title { font-weight: 500; }
        .track-artist { font-size: 0.85rem; color: var(--text-dim); }
        
        /* Tags */
        .tag {
            display: inline-block;
            padding: 0.2rem 0.6rem;
            background: var(--surface2);
            border-radius: 4px;
            font-size: 0.7rem;
            margin: 0.15rem;
        }
        
        .tag-synthwave { background: #7c5cff30; color: var(--accent); }
        .tag-ambient { background: #4ade8030; color: var(--green); }
        .tag-electronic { background: #ff6b9d30; color: var(--accent2); }
        
        /* Buttons */
        .btn {
            display: inline-block;
            padding: 0.5rem 1rem;
            background: var(--accent);
            color: white;
            border: none;
            border-radius: 6px;
            cursor: pointer;
            font-size: 0.85rem;
            text-decoration: none;
            transition: opacity 0.2s;
        }
        
        .btn:hover { opacity: 0.8; }
        .btn-outline {
            background: transparent;
            border: 1px solid var(--border);
            color: var(--text);
        }
        
        /* Form */
        input, select {
            background: var(--surface2);
            border: 1px solid var(--border);
            color: var(--text);
            padding: 0.5rem 0.75rem;
            border-radius: 6px;
            font-size: 0.85rem;
        }
        
        /* Progress bar */
        .progress {
            height: 8px;
            background: var(--surface2);
            border-radius: 4px;
            overflow: hidden;
        }
        
        .progress-bar {
            height: 100%;
            border-radius: 4px;
            transition: width 0.3s;
        }
        
        /* Recommendations */
        .rec-card {
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 1rem;
            margin-bottom: 0.75rem;
        }
        
        .rec-title { font-weight: 500; }
        .rec-artist { font-size: 0.85rem; color: var(--text-dim); }
        .rec-reason { font-size: 0.75rem; color: var(--accent2); margin-top: 0.25rem; }
        .rec-score { font-size: 0.85rem; color: var(--green); }
        
        /* Hidden */
        .hidden { display: none; }
        
        /* Section titles */
        h2 { font-size: 1.1rem; font-weight: 600; margin-bottom: 1rem; }
        h3 { font-size: 0.9rem; font-weight: 600; margin-bottom: 0.75rem; color: var(--text-dim); text-transform: uppercase; letter-spacing: 0.05em; }
    </style>
</head>
<body>
    <div class="header">
        <div class="logo">RecoMuse <span>Music Intelligence</span></div>
        <nav class="nav">
            <a href="#" onclick="showSection('overview')" class="active" id="nav-overview">Overview</a>
            <a href="#" onclick="showSection('catalog')" id="nav-catalog">Catalog</a>
            <a href="#" onclick="showSection('recommend')" id="nav-recommend">Recommend</a>
            <a href="#" onclick="showSection('distribution')" id="nav-distribution">Distribution</a>
        </nav>
    </div>
    
    <div class="main">
        <!-- Overview Section -->
        <section id="section-overview">
            <div class="grid grid-4">
                <div class="stat">
                    <div class="stat-value" id="stat-tracks">0</div>
                    <div class="stat-label">Tracks</div>
                </div>
                <div class="stat">
                    <div class="stat-value" id="stat-genres">0</div>
                    <div class="stat-label">Genres</div>
                </div>
                <div class="stat">
                    <div class="stat-value" id="stat-duration">0h</div>
                    <div class="stat-label">Total Duration</div>
                </div>
                <div class="stat">
                    <div class="stat-value" id="stat-readiness">0%</div>
                    <div class="stat-label">Spotify Ready</div>
                </div>
            </div>
            
            <div class="grid grid-2" style="margin-top: 1.5rem;">
                <div class="card">
                    <h3>Genres Distribution</h3>
                    <div id="genres-chart" style="min-height: 200px;">
                        <p style="color: var(--text-dim);">Loading...</p>
                    </div>
                </div>
                <div class="card">
                    <h3>Audio Features Radar</h3>
                    <div id="features-chart" style="min-height: 200px;">
                        <p style="color: var(--text-dim);">Select a track to see features</p>
                    </div>
                </div>
            </div>
            
            <div class="card" style="margin-top: 1.5rem;">
                <h3>Recent Tracks</h3>
                <div id="recent-tracks" style="display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 0.75rem;">
                </div>
            </div>
        </section>
        
        <!-- Catalog Section -->
        <section id="section-catalog" class="hidden">
            <div class="card">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
                    <h2>Catalog</h2>
                    <div style="display: flex; gap: 0.5rem;">
                        <input type="text" id="catalog-search" placeholder="Search tracks..." onkeyup="filterCatalog()">
                        <button class="btn" onclick="loadCatalog()">Refresh</button>
                    </div>
                </div>
                <div style="max-height: 600px; overflow-y: auto;">
                    <table class="table" id="catalog-table">
                        <thead>
                            <tr>
                                <th>Title</th>
                                <th>Artist</th>
                                <th>Genre</th>
                                <th>Tempo</th>
                                <th>Duration</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody id="catalog-body">
                        </tbody>
                    </table>
                </div>
            </div>
        </section>
        
        <!-- Recommend Section -->
        <section id="section-recommend" class="hidden">
            <div class="grid grid-2">
                <div class="card">
                    <h3>Select a Track</h3>
                    <select id="recommend-track" onchange="loadRecommendations()" style="width: 100%; margin-bottom: 1rem;">
                        <option value="">Choose a track...</option>
                    </select>
                    
                    <div id="selected-track-info" class="hidden">
                        <div class="track-item" style="background: var(--surface2); margin-bottom: 1rem;">
                            <div>
                                <div class="track-title" id="selected-title">-</div>
                                <div class="track-artist" id="selected-artist">-</div>
                            </div>
                        </div>
                        
                        <h3>Audio Features</h3>
                        <div id="selected-features" style="font-size: 0.85rem;"></div>
                    </div>
                </div>
                
                <div class="card">
                    <h3>Recommendations</h3>
                    <div id="recommendations-list">
                        <p style="color: var(--text-dim);">Select a track to see recommendations</p>
                    </div>
                </div>
            </div>
        </section>
        
        <!-- Distribution Section -->
        <section id="section-distribution" class="hidden">
            <div class="grid grid-3">
                <div class="stat">
                    <div class="stat-value" id="dist-spotify">0%</div>
                    <div class="stat-label">Spotify Ready</div>
                    <div class="progress" style="margin-top: 0.5rem;">
                        <div class="progress-bar" id="dist-spotify-bar" style="width: 0%; background: var(--green);"></div>
                    </div>
                </div>
                <div class="stat">
                    <div class="stat-value" id="dist-youtube">0%</div>
                    <div class="stat-label">YouTube Ready</div>
                    <div class="progress" style="margin-top: 0.5rem;">
                        <div class="progress-bar" id="dist-youtube-bar" style="width: 0%; background: var(--red);"></div>
                    </div>
                </div>
                <div class="stat">
                    <div class="stat-value" id="dist-apple">0%</div>
                    <div class="stat-label">Apple Ready</div>
                    <div class="progress" style="margin-top: 0.5rem;">
                        <div class="progress-bar" id="dist-apple-bar" style="width: 0%; background: var(--accent2);"></div>
                    </div>
                </div>
            </div>
            
            <div class="card" style="margin-top: 1.5rem;">
                <h2>Issues Report</h2>
                <div id="issues-list">
                    <p style="color: var(--text-dim);">No issues or catalog not loaded</p>
                </div>
            </div>
        </section>
    </div>
    
    <script>
        // Global state
        let currentSection = 'overview';
        let tracks = [];
        let stats = {};
        
        // Initialize
        document.addEventListener('DOMContentLoaded', () => {
            loadData();
        });
        
        async function loadData() {
            try {
                const res = await fetch('/api/stats');
                stats = await res.json();
                updateOverviewStats();
                
                const tracksRes = await fetch('/api/tracks');
                tracks = await tracksRes.json();
                updateRecentTracks();
                updateCatalogTable();
                updateTrackSelect();
                updateGenresChart();
                
                const distRes = await fetch('/api/analysis');
                const dist = await distRes.json();
                updateDistributionStats(dist);
            } catch (e) {
                console.error('Error loading data:', e);
            }
        }
        
        function updateOverviewStats() {
            document.getElementById('stat-tracks').textContent = stats.total_tracks || 0;
            document.getElementById('stat-genres').textContent = stats.genres || 0;
            const hours = stats.avg_duration_min ? Math.round(stats.avg_duration_min * (stats.total_tracks || 0) / 60) : 0;
            document.getElementById('stat-duration').textContent = hours + 'h';
        }
        
        function updateRecentTracks() {
            const container = document.getElementById('recent-tracks');
            const recent = tracks.slice(0, 8);
            container.innerHTML = recent.map(t => `
                <div class="track-item" onclick="selectTrack('${t.id}')">
                    <div style="flex: 1;">
                        <div class="track-title">${t.title}</div>
                        <div class="track-artist">${t.artist}</div>
                        <div style="margin-top: 0.5rem;">
                            ${(t.genre || []).map(g => \`<span class="tag">\${g}</span>\`).join('')}
                        </div>
                    </div>
                    <div style="color: var(--text-dim); font-size: 0.8rem;">
                        \${Math.floor(t.duration_sec / 60)}:\${String(t.duration_sec % 60).padStart(2, '0')}
                    </div>
                </div>
            `).join('');
        }
        
        function updateCatalogTable() {
            const tbody = document.getElementById('catalog-body');
            tbody.innerHTML = tracks.map(t => `
                <tr>
                    <td><strong>\${t.title}</strong></td>
                    <td>\${t.artist}</td>
                    <td>\${(t.genre || []).slice(0, 2).map(g => \`<span class="tag">\${g}</span>\`).join('')}</td>
                    <td>\${t.tempo} BPM</td>
                    <td>\${Math.floor(t.duration_sec / 60)}:\${String(t.duration_sec % 60).padStart(2, '0')}</td>
                    <td><button class="btn-outline" onclick="selectTrack('${t.id}')">Recommend</button></td>
                </tr>
            `).join('');
        }
        
        function updateTrackSelect() {
            const select = document.getElementById('recommend-track');
            select.innerHTML = '<option value="">Choose a track...</option>' + 
                tracks.map(t => `<option value="\${t.id}">\${t.title} — \${t.artist}</option>`).join('');
        }
        
        function updateGenresChart() {
            const genres = {};
            tracks.forEach(t => {
                (t.genre || []).forEach(g => {
                    genres[g] = (genres[g] || 0) + 1;
                });
            });
            
            const sorted = Object.entries(genres).sort((a, b) => b[1] - a[1]).slice(0, 10);
            const container = document.getElementById('genres-chart');
            
            container.innerHTML = sorted.map(([genre, count]) => `
                <div style="display: flex; align-items: center; gap: 0.75rem; margin-bottom: 0.5rem;">
                    <span style="width: 100px; font-size: 0.85rem;">\${genre}</span>
                    <div class="progress" style="flex: 1;">
                        <div class="progress-bar" style="width: \${(count / tracks.length) * 100}%; background: var(--accent);"></div>
                    </div>
                    <span style="color: var(--text-dim); font-size: 0.8rem;">\${count}</span>
                </div>
            `).join('');
        }
        
        function updateDistributionStats(dist) {
            const spotify = dist.avg_spotify_readiness || 0;
            const youtube = dist.avg_youtube_readiness || 0;
            const apple = dist.avg_apple_readiness || 0;
            
            document.getElementById('dist-spotify').textContent = Math.round(spotify) + '%';
            document.getElementById('dist-youtube').textContent = Math.round(youtube) + '%';
            document.getElementById('dist-apple').textContent = Math.round(apple) + '%';
            
            document.getElementById('dist-spotify-bar').style.width = spotify + '%';
            document.getElementById('dist-youtube-bar').style.width = youtube + '%';
            document.getElementById('dist-apple-bar').style.width = apple + '%';
        }
        
        async function loadRecommendations() {
            const trackId = document.getElementById('recommend-track').value;
            if (!trackId) return;
            
            try {
                // Load recommendations
                const res = await fetch(\`/api/recommend/\${trackId}\`);
                const recs = await res.json();
                
                const container = document.getElementById('recommendations-list');
                if (recs.length === 0) {
                    container.innerHTML = '<p style="color: var(--text-dim);">No recommendations</p>';
                } else {
                    container.innerHTML = recs.map(r => `
                        <div class="rec-card">
                            <div style="display: flex; justify-content: space-between;">
                                <div>
                                    <div class="rec-title">\${r.title}</div>
                                    <div class="rec-artist">\${r.artist}</div>
                                    <div class="rec-reason">\${r.reason}</div>
                                </div>
                                <div class="rec-score">\${(r.score * 100).toFixed(0)}%</div>
                            </div>
                        </div>
                    `).join('');
                }
                
                // Update selected track info
                const track = tracks.find(t => t.id === trackId);
                if (track) {
                    document.getElementById('selected-title').textContent = track.title;
                    document.getElementById('selected-artist').textContent = track.artist;
                    document.getElementById('selected-track-info').classList.remove('hidden');
                }
                
                // Show recommend section
                showSection('recommend');
            } catch (e) {
                console.error('Error loading recommendations:', e);
            }
        }
        
        function selectTrack(trackId) {
            document.getElementById('recommend-track').value = trackId;
            loadRecommendations();
        }
        
        function filterCatalog() {
            const query = document.getElementById('catalog-search').value.toLowerCase();
            const rows = document.getElementById('catalog-body').querySelectorAll('tr');
            rows.forEach(row => {
                const text = row.textContent.toLowerCase();
                row.style.display = text.includes(query) ? '' : 'none';
            });
        }
        
        function showSection(section) {
            // Hide all
            document.querySelectorAll('section').forEach(s => s.classList.add('hidden'));
            document.querySelectorAll('.nav a').forEach(a => a.classList.remove('active'));
            
            // Show selected
            document.getElementById(\`section-\${section}\`).classList.remove('hidden');
            document.getElementById(\`nav-\${section}\`).classList.add('active');
            
            currentSection = section;
        }
    </script>
</body>
</html>
"""


# =============================================================================
# FLASK ROUTES
# =============================================================================

@app.route("/")
def index():
    """Dashboard page."""
    return INDEX_TEMPLATE


@app.route("/api/stats")
def api_stats():
    """Return catalog statistics."""
    return jsonify(dm.get_stats())


@app.route("/api/tracks")
def api_tracks():
    """Return all tracks."""
    limit = request.args.get("limit", 100, type=int)
    return jsonify(dm.get_tracks(limit=limit))


@app.route("/api/genres")
def api_genres():
    """Return all genres."""
    return jsonify(dm.get_genres())


@app.route("/api/recommend/<track_id>")
def api_recommend(track_id):
    """Return recommendations for a track."""
    top_k = request.args.get("top_k", 8, type=int)
    return jsonify(dm.get_recommendations(track_id, top_k=top_k))


@app.route("/api/analysis")
def api_analysis():
    """Return distribution analysis summary."""
    return jsonify(dm.get_analysis_summary())


@app.route("/api/issues")
def api_issues():
    """Return issues report."""
    return jsonify(dm.get_issues_report())


@app.route("/api/scan", methods=["POST"])
def api_scan():
    """Scan a directory."""
    data = request.get_json()
    directory = data.get("directory", "")
    if not directory:
        return jsonify({"error": "No directory provided"}), 400
    
    result = dm.scan_directory(directory)
    return jsonify(result)


@app.route("/api/load", methods=["POST"])
def api_load():
    """Load a catalog file."""
    data = request.get_json()
    path = data.get("path", "")
    if not path:
        return jsonify({"error": "No path provided"}), 400
    
    success = dm.load_catalog(path)
    if success:
        return jsonify({"status": "ok", "stats": dm.get_stats()})
    else:
        return jsonify({"error": "Failed to load catalog"}), 400


# =============================================================================
# MAIN
# =============================================================================

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="RecoMuse Dashboard")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind to")
    parser.add_argument("--port", default=5000, type=int, help="Port to bind to")
    parser.add_argument("--catalog", help="Path to catalog JSON to load on startup")
    
    args = parser.parse_args()
    
    if args.catalog:
        dm.load_catalog(args.catalog)
    
    print(f"""
╭──────────────────────────────────────────╮
│   🎵 RecoMuse Dashboard                  │
│                                          │
│   http://{args.host}:{args.port}                │
│                                          │
│   Press Ctrl+C to stop                   │
╰──────────────────────────────────────────╯
    """)
    
    app.run(host=args.host, port=args.port, debug=True)
