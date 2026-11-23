"""Analyse d'un maillage OBJ (le format d'export habituel de ZBrush) en Python pur.

Produit un descripteur d'asset compatible avec game-asset-validator, un par objet / groupe (`o` / `g`),
ce qui correspond aux SubTools exportés ensemble par ZBrush.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class _Mesh:
    name: str
    tri_count: int = 0
    has_uv: bool = False
    materials: set = field(default_factory=set)
    min_xyz: list = field(default_factory=lambda: [float("inf")] * 3)
    max_xyz: list = field(default_factory=lambda: [float("-inf")] * 3)
    vertex_ids: set = field(default_factory=set)


def analyze_obj(path: str, unit_scale: float = 1.0) -> list[dict]:
    """unit_scale : mètres par unité de l'OBJ (1.0 si l'OBJ est déjà en mètres, 0.01 s'il est en centimètres)."""
    stem = Path(path).stem
    vertices: list[tuple[float, float, float]] = []
    meshes: dict[str, _Mesh] = {}
    current = meshes.setdefault(stem, _Mesh(stem))
    material = None

    with open(path, encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            parts = raw.split()
            if not parts:
                continue
            key = parts[0]
            if key == "v" and len(parts) >= 4:
                vertices.append((float(parts[1]), float(parts[2]), float(parts[3])))
            elif key in ("o", "g") and len(parts) >= 2:
                name = parts[1]
                current = meshes.setdefault(name, _Mesh(name))
            elif key == "usemtl" and len(parts) >= 2:
                material = parts[1]
            elif key == "f" and len(parts) >= 4:
                corners = parts[1:]
                current.tri_count += len(corners) - 2   # triangulation d'un polygone à n côtés
                if material:
                    current.materials.add(material)
                for corner in corners:
                    fields = corner.split("/")
                    current.vertex_ids.add(int(fields[0]))
                    if len(fields) > 1 and fields[1]:
                        current.has_uv = True

    assets = []
    for mesh in meshes.values():
        if mesh.tri_count == 0:
            continue
        for vid in mesh.vertex_ids:
            idx = vid - 1 if vid > 0 else len(vertices) + vid   # indices OBJ : base 1, ou négatifs (relatifs)
            for axis in range(3):
                mesh.min_xyz[axis] = min(mesh.min_xyz[axis], vertices[idx][axis])
                mesh.max_xyz[axis] = max(mesh.max_xyz[axis], vertices[idx][axis])
        assets.append({
            "name": mesh.name,
            "kind": "static_mesh",
            "tri_count": mesh.tri_count,
            "has_uv": mesh.has_uv,
            "materials": len(mesh.materials),
            "scale": [1.0, 1.0, 1.0],   # un OBJ est « cuit » : l'échelle est déjà appliquée
            "dimensions": [round((hi - lo) * unit_scale, 4) for lo, hi in zip(mesh.min_xyz, mesh.max_xyz)],
            "textures": [],
        })
    return assets
