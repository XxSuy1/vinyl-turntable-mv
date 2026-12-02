"""Cinema Edition (v2.0) procedural multi-camera vinyl turntable & transforming stage kit.

Zero external textures, zero external fonts, and zero portraits required:
- ``cinema_audio_driver``: 3-band beat-reactive envelopes, Blender 5.x/4.x Layered Action bakers,
  ``scene.timeline_markers`` zero-smear camera cut binder, and native C++ ``AVERAGE`` 3D-noise dissolve.
- ``cinema_turntable``: 1980s retro grand cinema marquee arch turntable, 35mm dual-reel projector,
  anti-washout procedural backlit signbox, spotlight gimbal tonearm, and nocturnal balcony backdrop.
- ``cinema_stage_jazz``: 8-camera, 3-act transforming miniature jazz ballroom (cabaret booths ->
  unfolding begonia bi-fold doors & grand piano -> descending crystal chandelier & waltzing couple).
"""

from .cinema_audio_driver import (
    bake_color_curve,
    bake_scalar_curve,
    bake_transform_curve,
    beat_pulse,
    bind_camera_cuts,
    inject_collection_dissolve,
    inject_field_dissolve,
    load_3band_audio,
    loop_envelope,
    make_synthetic_audio,
    sample_band,
    smooth_step,
    smoother_step,
    window_envelope,
)

__all__ = [
    "bake_color_curve",
    "bake_scalar_curve",
    "bake_transform_curve",
    "beat_pulse",
    "bind_camera_cuts",
    "inject_collection_dissolve",
    "inject_field_dissolve",
    "load_3band_audio",
    "loop_envelope",
    "make_synthetic_audio",
    "sample_band",
    "smooth_step",
    "smoother_step",
    "window_envelope",
]
