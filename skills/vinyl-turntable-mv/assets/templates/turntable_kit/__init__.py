"""Procedural Blender miniature vinyl turntable hardware & animation kit.

Distilled from a production Blender 5.3 miniature vinyl turntable MV project.
100% procedural Cycles PBR shaders (zero external textures required) and strict
coordinate/clearance contracts for seamless loop MV production.
"""

from .primitives import (
    add_ao_weather,
    arc_strip,
    box,
    cyl,
    fresh_material,
    lathe,
    lathe_ring_closed,
    obj_from_bm,
    proc_pbr,
    radial_bar_polar,
    segment_bar,
    set_collection,
    sphere,
    tube_sweep,
)
from .turntable_hardware import (
    DEFAULT_COORDS,
    build_platter_assembly,
    build_plinth,
    build_tonearm,
    build_turntable,
)

__all__ = [
    "DEFAULT_COORDS",
    "add_ao_weather",
    "arc_strip",
    "box",
    "build_platter_assembly",
    "build_plinth",
    "build_tonearm",
    "build_turntable",
    "cyl",
    "fresh_material",
    "lathe",
    "lathe_ring_closed",
    "obj_from_bm",
    "proc_pbr",
    "radial_bar_polar",
    "segment_bar",
    "set_collection",
    "sphere",
    "tube_sweep",
]
