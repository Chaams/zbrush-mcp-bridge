import pytest
from game_asset_validator import validate

from src.decimation import suggest_ratio, zbrush_script_template
from src.obj_analysis import analyze_obj

CUBE_OBJ = """# cube avec UV, 6 quads = 12 triangles
o Crate
v 0 0 0
v 2 0 0
v 2 1 0
v 0 1 0
v 0 0 1
v 2 0 1
v 2 1 1
v 0 1 1
vt 0 0
vt 1 0
vt 1 1
vt 0 1
usemtl wood
f 1/1 2/2 3/3 4/4
f 5/1 6/2 7/3 8/4
f 1/1 2/2 6/3 5/4
f 2/1 3/2 7/3 6/4
f 3/1 4/2 8/3 7/4
f 4/1 1/2 5/3 8/4
"""


def write_obj(tmp_path, text, name="SM_Crate.obj"):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return str(path)


def grid_obj(n):
    """Grille n x n de quads, sans UV : 2*n*n triangles."""
    lines = ["o Sculpt"]
    for y in range(n + 1):
        for x in range(n + 1):
            lines.append(f"v {x} {y} 0")
    for y in range(n):
        for x in range(n):
            a = y * (n + 1) + x + 1
            lines.append(f"f {a} {a + 1} {a + n + 2} {a + n + 1}")
    return "\n".join(lines)


def test_quads_are_counted_as_two_triangles(tmp_path):
    asset = analyze_obj(write_obj(tmp_path, CUBE_OBJ))[0]
    assert asset["name"] == "Crate" and asset["tri_count"] == 12
    assert asset["has_uv"] and asset["materials"] == 1
    assert asset["dimensions"] == [2.0, 1.0, 1.0]


def test_unit_scale_converts_to_meters(tmp_path):
    asset = analyze_obj(write_obj(tmp_path, CUBE_OBJ), unit_scale=0.01)[0]
    assert asset["dimensions"] == [0.02, 0.01, 0.01]


def test_ngon_triangulation(tmp_path):
    pentagon = "o P\nv 0 0 0\nv 1 0 0\nv 1 1 0\nv 0.5 1.5 0\nv 0 1 0\nf 1 2 3 4 5\n"
    assert analyze_obj(write_obj(tmp_path, pentagon))[0]["tri_count"] == 3


def test_subtools_become_separate_assets(tmp_path):
    two = "o Head\nv 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\no Body\nv 0 0 1\nv 1 0 1\nv 0 1 1\nf 4 5 6\n"
    assets = analyze_obj(write_obj(tmp_path, two))
    assert {a["name"] for a in assets} == {"Head", "Body"}


def test_negative_indices_are_supported(tmp_path):
    neg = "o N\nv 0 0 0\nv 3 0 0\nv 0 3 0\nf -3 -2 -1\n"
    assert analyze_obj(write_obj(tmp_path, neg))[0]["dimensions"][:2] == [3.0, 3.0]


def test_mesh_without_uv_is_flagged_by_validator(tmp_path):
    asset = analyze_obj(write_obj(tmp_path, grid_obj(4)))[0]
    assert "UV_MISSING" in {i.code for i in validate(asset, "pc").issues}


def test_sculpt_over_budget_needs_decimation(tmp_path):
    asset = analyze_obj(write_obj(tmp_path, grid_obj(100)))[0]     # 20 000 triangles
    s = suggest_ratio(asset["tri_count"], "mobile")                 # budget 5 000
    assert asset["tri_count"] == 20_000 and s["needs_decimation"]
    assert s["target_tris"] <= 5_000 * 1.0 and s["ratio"] == pytest.approx(0.225, abs=1e-3)


def test_asset_under_budget_is_left_alone():
    s = suggest_ratio(1_000, "pc")
    assert not s["needs_decimation"] and s["ratio"] == 1.0


def test_extreme_sculpt_hits_decimation_floor_and_requires_retopology():
    """50 M triangles pour un budget de 5 000 : la décimation seule (plancher 0,1 %) ne suffit pas."""
    s = suggest_ratio(50_000_000, "mobile")
    assert s["ratio"] == 0.001 and s["target_tris"] == 50_000
    assert not s["reachable_by_decimation"]
    assert suggest_ratio(20_000, "mobile")["reachable_by_decimation"]


def test_script_recommends_retopology_when_decimation_is_not_enough():
    script = zbrush_script_template("Dragon", suggest_ratio(50_000_000, "mobile"))
    assert "retopolog" in script.lower()


def test_zscript_template_mentions_target_percent():
    s = suggest_ratio(2_000_000, "pc")
    script = zbrush_script_template("Dragon", s)
    assert str(s["percent"]) in script and "Decimation Master" in script


def test_no_script_work_when_under_budget():
    assert "aucune décimation" in zbrush_script_template("Crate", suggest_ratio(100, "pc"))


def test_unknown_profile_and_zero_tris():
    with pytest.raises(ValueError):
        suggest_ratio(100, "console")
    with pytest.raises(ValueError):
        suggest_ratio(0, "pc")
