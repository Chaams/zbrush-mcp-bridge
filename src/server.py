"""Serveur MCP « zbrush-bridge » : analyse les OBJ exportés de ZBrush, les valide et conseille la décimation.

Lancer :  python -m src.server
"""
from __future__ import annotations

from game_asset_validator import validate
from mcp.server.fastmcp import FastMCP

from .decimation import suggest_ratio, zbrush_script_template
from .obj_analysis import analyze_obj

mcp = FastMCP("zbrush-bridge")


@mcp.tool()
def analyze_export(obj_path: str, unit_scale: float = 1.0) -> list[dict]:
    """Analyse un OBJ exporté de ZBrush : triangles, UV, matériaux, dimensions (un asset par SubTool/groupe)."""
    return analyze_obj(obj_path, unit_scale)


@mcp.tool()
def validate_export(obj_path: str, profile: str = "pc", unit_scale: float = 1.0) -> list[dict]:
    """Valide chaque SubTool d'un OBJ contre un profil de jeu (mobile | pc | hero)."""
    return [validate(a, profile).to_dict() for a in analyze_obj(obj_path, unit_scale)]


@mcp.tool()
def decimation_plan(obj_path: str, profile: str = "pc", unit_scale: float = 1.0) -> list[dict]:
    """Pour chaque SubTool : faut-il décimer, de combien (%), et un gabarit de ZScript à vérifier puis exécuter."""
    plan = []
    for asset in analyze_obj(obj_path, unit_scale):
        suggestion = suggest_ratio(asset["tri_count"], profile)
        plan.append({"asset": asset["name"], "tri_count": asset["tri_count"], **suggestion,
                     "zscript": zbrush_script_template(asset["name"], suggestion)})
    return plan


if __name__ == "__main__":
    mcp.run()
