"""Conseils de décimation : quel pourcentage de polygones garder pour entrer dans le budget d'un profil ?

Typiquement : une sculpture ZBrush de plusieurs millions de triangles doit être décimée (ou retopologisée)
puis ses détails « cuits » dans une normal map avant d'aller dans le moteur de jeu.
"""
from __future__ import annotations

from game_asset_validator.rules import PROFILES

SAFETY = 0.9          # on vise 90 % du budget pour garder de la marge
MIN_RATIO = 0.001     # en dessous, la décimation automatique détruit la silhouette : retopologie nécessaire


def suggest_ratio(tri_count: int, profile: str) -> dict:
    if profile not in PROFILES:
        raise ValueError(f"profil inconnu : {profile!r}")
    if tri_count <= 0:
        raise ValueError("tri_count doit être positif")
    budget = PROFILES[profile]["tri_budget"]
    if tri_count <= budget:
        return {"needs_decimation": False, "ratio": 1.0, "percent": 100.0, "target_tris": tri_count,
                "budget": budget, "reachable_by_decimation": True}
    ratio = max(MIN_RATIO, min(1.0, budget * SAFETY / tri_count))
    target = int(tri_count * ratio)
    return {"needs_decimation": True, "ratio": round(ratio, 5), "percent": round(ratio * 100, 3),
            "target_tris": target, "budget": budget, "reachable_by_decimation": target <= budget}


def zbrush_script_template(asset: str, suggestion: dict) -> str:
    """Gabarit de ZScript. Les chemins de l'interface varient selon les versions de ZBrush :
    vérifiez-les dans votre ZBrush avant de l'exécuter (ZScript > Load)."""
    if not suggestion["needs_decimation"]:
        return f'[Note,"{asset} : déjà sous le budget, aucune décimation nécessaire."]'
    if not suggestion["reachable_by_decimation"]:
        return (f'[Note,"{asset} : trop dense pour le budget {suggestion["budget"]} - la décimation seule '
                f'dégraderait la silhouette. Faites une retopologie (ZRemesher), puis cuisez les détails '
                f'dans une normal map."]')
    return (
        f'// Gabarit pour {asset} - vérifiez les chemins d\'interface dans votre version de ZBrush\n'
        f'[Note,"Réglez Zplugin > Decimation Master > % of decimation sur {suggestion["percent"]} '
        f'(cible : {suggestion["target_tris"]} triangles, budget {suggestion["budget"]})."]\n'
        f'[IPress,Zplugin:Decimation Master:Pre-process Current]\n'
        f'[IPress,Zplugin:Decimation Master:Decimate Current]\n'
    )
