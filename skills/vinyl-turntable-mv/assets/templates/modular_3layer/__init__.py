"""v3.0 Modular 3-Layer Vinyl Asset Library (Turntables x Stages x Backdrops).

Zero external textures, zero external fonts, Blender 5.3+ Cycles compatible.
Provides 8 sculptural turntables x 6 foreground stages x 6 atmospheric backdrops
= 288 modular combinations across 3 visual styles (`pbr`, `arcane`, `cel`).
"""

from __future__ import annotations

from .stylized_kit import (
    BACKDROP_MIN_Y,
    HERO_CAM_FSTOP,
    HERO_CAM_LENS_MM,
    HERO_CAM_LOC,
    HERO_CAM_ROT_DEG,
    HERO_CAM_SENSOR_MM,
    STAGE_CLIFF_MAX_Y,
    VINYL_RADIUS,
    VINYL_TOP_Z,
    add_beveled_box,
    add_beveled_cyl,
    add_torus_ring,
    add_tube_path,
    add_uv_sphere,
    clear_scene,
    ensure_collection,
    make_anti_washout_plaque,
    make_cel_mat,
    make_impasto_mat,
    make_pbr_mat,
    make_style_mat,
    make_vinyl_mat,
    setup_3layer_lighting,
    setup_locked_camera,
    setup_render,
)
from .turntable_pack import TURNTABLE_CATALOG, build_turntable

try:
    from .stage_pack import STAGE_CATALOG, build_stage
except ImportError:
    STAGE_CATALOG = {}
    build_stage = None

try:
    from .backdrop_pack import BACKDROP_CATALOG, build_backdrop
except ImportError:
    BACKDROP_CATALOG = {}
    build_backdrop = None

__all__ = [
    "VINYL_TOP_Z",
    "VINYL_RADIUS",
    "STAGE_CLIFF_MAX_Y",
    "BACKDROP_MIN_Y",
    "HERO_CAM_LOC",
    "HERO_CAM_ROT_DEG",
    "HERO_CAM_LENS_MM",
    "HERO_CAM_SENSOR_MM",
    "HERO_CAM_FSTOP",
    "ensure_collection",
    "clear_scene",
    "add_beveled_box",
    "add_beveled_cyl",
    "add_torus_ring",
    "add_tube_path",
    "add_uv_sphere",
    "make_pbr_mat",
    "make_impasto_mat",
    "make_cel_mat",
    "make_style_mat",
    "make_vinyl_mat",
    "make_anti_washout_plaque",
    "setup_locked_camera",
    "setup_render",
    "setup_3layer_lighting",
    "TURNTABLE_CATALOG",
    "build_turntable",
    "STAGE_CATALOG",
    "build_stage",
    "BACKDROP_CATALOG",
    "build_backdrop",
]
