"""
similarity.py — Mesures de similarité entre tracks

Implémente plusieurs métriques :
- Cosine similarity (recommandée)
- Euclidean distance
- Pearson correlation
"""

import math
from typing import List, Dict, Any


def cosine_similarity(vec_a: Dict[str, float], vec_b: Dict[str, float]) -> float:
    """
    Calcule la similarité cosinus entre deux vecteurs de features.
    
    Retourne une valeur entre 0.0 (complètement différent) et 1.0 (identique).
    """
    # Éléments communs
    common_keys = set(vec_a.keys()) & set(vec_b.keys())
    
    if not common_keys:
        return 0.0
    
    # Calcul du dot product et des normes
    dot_product = sum(vec_a[k] * vec_b[k] for k in common_keys)
    norm_a = math.sqrt(sum(vec_a[k] ** 2 for k in vec_a.keys()))
    norm_b = math.sqrt(sum(vec_b[k] ** 2 for k in vec_b.keys()))
    
    if norm_a == 0 or norm_b == 0:
        return 0.0
    
    similarity = dot_product / (norm_a * norm_b)
    
    # Cosine similarity est entre -1 et 1, on ramène à 0-1
    return (similarity + 1) / 2


def euclidean_distance(vec_a: Dict[str, float], vec_b: Dict[str, float]) -> float:
    """
    Calcule la distance euclidienne entre deux vecteurs.
    
    Retourne une valeur entre 0.0 (identique) et 1.0+ (très différent).
    Normalisé pour comparabilité avec les autres métriques.
    """
    common_keys = set(vec_a.keys()) & set(vec_b.keys())
    
    if not common_keys:
        return 1.0  # Max distance si aucun overlap
    
    squared_sum = sum((vec_a[k] - vec_b[k]) ** 2 for k in common_keys)
    distance = math.sqrt(squared_sum)
    
    # Normalisation approximative (supposant valeurs entre 0-1)
    max_possible = math.sqrt(len(common_keys))
    normalized = distance / max_possible if max_possible > 0 else 0.0
    
    return min(normalized, 1.0)


def pearson_correlation(vec_a: Dict[str, float], vec_b: Dict[str, float]) -> float:
    """
    Calcule la corrélation de Pearson entre deux vecteurs.
    
    Retourne une valeur entre 0.0 et 1.0 (0 = pas de corrélation, 1 = parfaitement corrélé).
    """
    common_keys = set(vec_a.keys()) & set(vec_b.keys())
    
    if len(common_keys) < 2:
        return 0.0
    
    # Moyennes
    mean_a = sum(vec_a[k] for k in common_keys) / len(common_keys)
    mean_b = sum(vec_b[k] for k in common_keys) / len(common_keys)
    
    # Numérateur (covariance)
    covariance = sum((vec_a[k] - mean_a) * (vec_b[k] - mean_b) for k in common_keys)
    
    # Dénominateur (écarts-types)
    std_a = math.sqrt(sum((vec_a[k] - mean_a) ** 2 for k in common_keys))
    std_b = math.sqrt(sum((vec_b[k] - mean_b) ** 2 for k in common_keys))
    
    if std_a == 0 or std_b == 0:
        return 0.0
    
    correlation = covariance / (std_a * std_b)
    
    # Ramener de [-1, 1] à [0, 1]
    return (correlation + 1) / 2


def jaccard_similarity(set_a: List[str], set_b: List[str]) -> float:
    """
    Calcule la similarité Jaccard entre deux ensembles (genres, tags, moods).
    
    Retourne une valeur entre 0.0 et 1.0.
    """
    if not set_a and not set_b:
        return 0.0
    
    set_a, set_b = set(set_a), set(set_b)
    intersection = len(set_a & set_b)
    union = len(set_a | set_b)
    
    return intersection / union if union > 0 else 0.0


def combined_similarity(
    track_a: Dict[str, Any],
    track_b: Dict[str, Any],
    weights: Dict[str, float] = None
) -> float:
    """
    Calcule une similarité combinée tenant compte de :
    - Features audio (danceability, energy, valence, acousticness)
    - Tags (genres, moods, tags)
    
    Args:
        track_a: Track avec 'features' et listes de tags
        track_b: Track avec 'features' et listes de tags
        weights: Pondération des différents composants
    
    Returns:
        Score entre 0.0 et 1.0
    """
    if weights is None:
        weights = {"features": 0.6, "genre": 0.2, "mood": 0.1, "tags": 0.1}
    
    # Similarité sur les features audio
    feat_sim = cosine_similarity(track_a.get("features", {}), track_b.get("features", {}))
    
    # Similarité sur les genres
    genre_sim = jaccard_similarity(track_a.get("genre", []), track_b.get("genre", []))
    
    # Similarité sur les moods
    mood_sim = jaccard_similarity(track_a.get("mood", []), track_b.get("mood", []))
    
    # Similarité sur les tags
    tags_sim = jaccard_similarity(track_a.get("tags", []), track_b.get("tags", []))
    
    # Score pondéré
    score = (
        weights["features"] * feat_sim +
        weights["genre"] * genre_sim +
        weights["mood"] * mood_sim +
        weights["tags"] * tags_sim
    )
    
    return score


# --- Tests simples ---
if __name__ == "__main__":
    v1 = {"danceability": 0.8, "energy": 0.7, "valence": 0.6, "acousticness": 0.1}
    v2 = {"danceability": 0.85, "energy": 0.75, "valence": 0.65, "acousticness": 0.15}
    v3 = {"danceability": 0.2, "energy": 0.1, "valence": 0.3, "acousticness": 0.9}
    
    print(f"Cosine sim (v1, v2): {cosine_similarity(v1, v2):.3f}")  # Devrait être haut
    print(f"Cosine sim (v1, v3): {cosine_similarity(v1, v3):.3f}")  # Devrait être bas
    
    t1 = {"genre": ["synthwave", "electronic"], "features": v1}
    t2 = {"genre": ["synthwave", "ambient"], "features": v2}
    
    print(f"Combined sim (t1, t2): {combined_similarity(t1, t2):.3f}")
