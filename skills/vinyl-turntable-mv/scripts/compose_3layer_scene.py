#!/usr/bin/env python3
"""3-Layer Modular Vinyl Scene Composer (8 Turntables x 6 Stages x 6 Backdrops = 288 Worlds).

Mix and match any original procedural turntable, foreground stage, and deep
atmospheric backdrop in a single Blender CLI command — with zero external
textures, zero copyrighted assets, and a locked spatial contract:

- Layer 01 (Turntable) : footprint ``|X|<=0.26, |Y|<=0.22``, platter top ``Z=+0.098 m``, ``R=0.150 m``
- Layer 02 (Stage)     : foreground table/apron ``Y<=+0.42 m``, flat turntable deck at ``Z=0.000 m``
- Layer 03 (Backdrop)  : atmospheric architecture & sky cyclorama strictly at ``Y>=+0.58 m``

Rendering Styles (``--style``):
    - ``pbr``    — Clean physically-based studio/sci-fi lighting + subtle Fog Glow
    - ``arcane`` — Stylized painterly 2D-on-3D (impasto shaders + Anisotropic Kuwahara + Freestyle ink)
    - ``cel``    — Cycles-native hybrid cel/PBR ramp shading + crisp rim light (zero Freestyle overhead)

Examples:
    # List all 288 combinations (works with plain Python OR Blender)
    python compose_3layer_scene.py --list

    # Build a 3-layer .blend and render a 1080p preview
    blender -b --python compose_3layer_scene.py -- \\
        --turntable brass_orrery --stage mariner_trunk_desk \\
        --backdrop sunset_lighthouse_bay --style arcane --mood warm_gold \\
        --width 1920 --height 1080 --samples 64 \\
        --out ./scene_composed.blend --render ./scene_preview.png
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

_SCRIPT_DIR = Path(__file__).resolve().parent
_SKILL_DIR = _SCRIPT_DIR.parent
_TEMPLATES_DIR = _SKILL_DIR / "assets" / "templates"
if str(_TEMPLATES_DIR) not in sys.path:
    sys.path.insert(0, str(_TEMPLATES_DIR))


# Canonical v3.0 catalog registry (kept in sync with modular_3layer packs so
# `--list` and unit tests work cleanly even without Blender's `bpy` module).
TURNTABLES: Tuple[str, ...] = (
    "orbital_engine",
    "brass_orrery",
    "cryo_chess",
    "tramway_1987",
    "clockwork_reliquary",
    "porcelain_pavilion",
    "grand_opera",
    "cathedral_organ",
)

STAGES: Tuple[str, ...] = (
    "polar_mining_pit",
    "rain_tram_alley",
    "obsidian_altar",
    "lotus_mirror_pier",
    "opera_velvet_stage",
    "mariner_trunk_desk",
)

BACKDROPS: Tuple[str, ...] = (
    "frozen_megacity",
    "neon_rain_canyon",
    "gothic_rose_cathedral",
    "moonlit_ink_pavilion",
    "sunset_lighthouse_bay",
    "lantern_cloud_sea",
)

STYLES: Tuple[str, ...] = ("pbr", "arcane", "cel")
MOODS: Tuple[str, ...] = ("warm_gold", "cyber_cold", "crimson_noir", "jade_dawn")
CAMERA_MODES: Tuple[str, ...] = ("hero", "turntable_closeup", "wide_stage", "backdrop_showcase")


def get_catalog_summary() -> Dict[str, object]:
    """Return structured catalog counts and keys (works with or without bpy)."""
    t_keys = list(TURNTABLES)
    s_keys = list(STAGES)
    b_keys = list(BACKDROPS)
    try:
        from modular_3layer import backdrop_pack, stage_pack, turntable_pack  # type: ignore

        t_keys = list(turntable_pack.TURNTABLE_CATALOG.keys())
        s_keys = list(stage_pack.STAGE_CATALOG.keys())
        b_keys = list(backdrop_pack.BACKDROP_CATALOG.keys())
    except Exception:
        pass

    return {
        "turntables": t_keys,
        "stages": s_keys,
        "backdrops": b_keys,
        "styles": list(STYLES),
        "moods": list(MOODS),
        "camera_modes": list(CAMERA_MODES),
        "total_combinations": len(t_keys) * len(s_keys) * len(b_keys),
        "total_styled_variants": len(t_keys) * len(s_keys) * len(b_keys) * len(STYLES),
    }


def format_catalog_listing() -> str:
    """Render a crisp human-readable listing of all 288 modular combinations."""
    info = get_catalog_summary()
    t_keys: List[str] = info["turntables"]  # type: ignore[assignment]
    s_keys: List[str] = info["stages"]  # type: ignore[assignment]
    b_keys: List[str] = info["backdrops"]  # type: ignore[assignment]
    total = int(info["total_combinations"])  # type: ignore[arg-type]
    styled_total = int(info["total_styled_variants"])  # type: ignore[arg-type]

    lines = [
        "=== 3-Layer Modular Vinyl Scene Kit (v3.0) ===",
        f"Modular Matrix : {len(t_keys)} Turntables x {len(s_keys)} Stages x {len(b_keys)} Backdrops = {total} Combinations",
        f"With 3 Styles  : {styled_total} Styled Scene Presets (pbr / arcane / cel)",
        "",
        f"Layer 01 · Turntables ({len(t_keys)}):",
    ]
    for idx, name in enumerate(t_keys, 1):
        lines.append(f"  {idx:02d}. {name}")
    lines.append("")
    lines.append(f"Layer 02 · Stages ({len(s_keys)}):")
    for idx, name in enumerate(s_keys, 1):
        lines.append(f"  {idx:02d}. {name}")
    lines.append("")
    lines.append(f"Layer 03 · Backdrops ({len(b_keys)}):")
    for idx, name in enumerate(b_keys, 1):
        lines.append(f"  {idx:02d}. {name}")
    lines.append("")
    lines.append(f"Styles       : {', '.join(STYLES)}")
    lines.append(f"Lighting Mood: {', '.join(MOODS)}")
    lines.append(f"Camera Modes : {', '.join(CAMERA_MODES)}")
    lines.append("")
    lines.append("Quickstart Example:")
    lines.append(
        "  blender -b --python compose_3layer_scene.py -- "
        "--turntable brass_orrery --stage mariner_trunk_desk "
        "--backdrop sunset_lighthouse_bay --style arcane --mood warm_gold "
        "--width 1920 --height 1080 --samples 64 --out demo.blend --render demo.png"
    )
    return "\n".join(lines)


def _extract_cli_argv(argv: Optional[Sequence[str]] = None) -> List[str]:
    if argv is not None:
        return list(argv)
    if "--" in sys.argv:
        return sys.argv[sys.argv.index("--") + 1 :]
    return sys.argv[1:]


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="Compose any 3-Layer Modular Vinyl Scene (8 Turntables x 6 Stages x 6 Backdrops = 288 Worlds)."
    )
    ap.add_argument(
        "--turntable",
        choices=TURNTABLES + ("none",),
        default="brass_orrery",
        help="Layer 01 procedural turntable theme (or 'none').",
    )
    ap.add_argument(
        "--stage",
        choices=STAGES + ("none",),
        default="mariner_trunk_desk",
        help="Layer 02 foreground stage theme (or 'none').",
    )
    ap.add_argument(
        "--backdrop",
        choices=BACKDROPS + ("none",),
        default="sunset_lighthouse_bay",
        help="Layer 03 deep atmospheric backdrop theme (or 'none').",
    )
    ap.add_argument("--style", choices=STYLES, default="arcane", help="Rendering lookdev style.")
    ap.add_argument("--mood", choices=MOODS, default="warm_gold", help="3-layer lighting mood preset.")
    ap.add_argument("--camera-mode", choices=CAMERA_MODES, default="hero", help="Locked camera framing preset.")
    ap.add_argument("--width", type=int, default=1920, help="Render width in pixels.")
    ap.add_argument("--height", type=int, default=1080, help="Render height in pixels.")
    ap.add_argument("--samples", type=int, default=64, help="Cycles render sample count.")
    ap.add_argument("--device", type=str, default="AUTO", help="Render device: AUTO, OPTIX, CUDA, or CPU.")
    ap.add_argument("--out", type=Path, default=None, help="Output .blend path.")
    ap.add_argument("--render", type=Path, default=None, help="Optional still render output PNG path.")
    ap.add_argument("--list", action="store_true", help="Print all 288 modular combinations and exit.")
    ap.add_argument("--json-catalog", action="store_true", help="Print machine-readable JSON catalog and exit.")
    return ap.parse_args(_extract_cli_argv(argv))


def compose_scene(
    *,
    turntable: str = "brass_orrery",
    stage: str = "mariner_trunk_desk",
    backdrop: str = "sunset_lighthouse_bay",
    style: str = "arcane",
    mood: str = "warm_gold",
    camera_mode: str = "hero",
    width: int = 1920,
    height: int = 1080,
    samples: int = 64,
    device: str = "AUTO",
) -> Dict[str, object]:
    """Assemble the requested 3-layer scene inside the active Blender session."""
    import bpy  # type: ignore
    from modular_3layer import backdrop_pack, stage_pack, stylized_kit, turntable_pack  # type: ignore

    stylized_kit.clear_scene()
    scene = bpy.context.scene

    tt_col = None
    if turntable != "none":
        tt_col = turntable_pack.build_turntable(turntable, style=style)

    st_col = None
    if stage != "none":
        st_col = stage_pack.build_stage(stage, style=style)

    bd_col = None
    if backdrop != "none":
        bd_col = backdrop_pack.build_backdrop(backdrop, style=style)

    cam_obj = stylized_kit.setup_locked_camera(scene, mode=camera_mode)
    stylized_kit.setup_render(
        scene,
        style=style,
        width=width,
        height=height,
        samples=samples,
        device=device,
    )
    stylized_kit.setup_3layer_lighting(
        scene,
        mood=mood,
        style=style,
        turntable_col=tt_col,
        stage_col=st_col,
        backdrop_col=bd_col,
    )

    # Ensure any procedural PIL plaque textures are packed cleanly inside the .blend
    try:
        bpy.ops.file.pack_all()
    except Exception:
        pass

    return {
        "turntable": turntable,
        "stage": stage,
        "backdrop": backdrop,
        "style": style,
        "mood": mood,
        "camera_mode": camera_mode,
        "camera": cam_obj.name if cam_obj is not None else "",
        "resolution": [width, height],
        "samples": samples,
        "objects": len(bpy.data.objects),
        "materials": len(bpy.data.materials),
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.json_catalog:
        print(json.dumps(get_catalog_summary(), indent=2, ensure_ascii=False))
        return 0
    if args.list:
        print(format_catalog_listing())
        return 0

    try:
        import bpy  # type: ignore
    except ImportError:
        print(
            "ERROR: compose_3layer_scene.py must be invoked via Blender to build/render scenes:\n"
            "  blender -b --python compose_3layer_scene.py -- --turntable brass_orrery ...\n"
            "(Use `--list` or `--json-catalog` to inspect combinations with plain Python.)",
            file=sys.stderr,
        )
        return 2

    meta = compose_scene(
        turntable=args.turntable,
        stage=args.stage,
        backdrop=args.backdrop,
        style=args.style,
        mood=args.mood,
        camera_mode=args.camera_mode,
        width=args.width,
        height=args.height,
        samples=args.samples,
        device=args.device,
    )

    if args.out is not None:
        out_path = args.out.resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(out_path))
        meta["saved_blend"] = str(out_path)

    if args.render is not None:
        render_path = args.render.resolve()
        render_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.context.scene.render.filepath = str(render_path)
        bpy.ops.render.render(write_still=True)
        meta["rendered_image"] = str(render_path)

    print(json.dumps(meta, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
