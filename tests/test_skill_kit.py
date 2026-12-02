#!/usr/bin/env python3
"""Automated test suite & open-source hygiene audit for vinyl-turntable-mv.

Run with:
    python tests/test_skill_kit.py
"""

from __future__ import annotations

import ast
import json
import math
import re
import struct
import sys
import tempfile
import unittest
import wave
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "skills" / "vinyl-turntable-mv"
SCRIPTS_DIR = SKILL_DIR / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import cloud_microbatch_farm  # noqa: E402
import extract_3band_energy  # noqa: E402
import vu_meter_baker  # noqa: E402


def write_synthetic_wav(path: Path, sr: int = 22050, duration: float = 6.0) -> None:
    """Create a 16-bit stereo WAV: quiet first half, loud 120 BPM 90 Hz kicks in second half."""
    n = int(sr * duration)
    samples = []
    for i in range(n):
        t = i / float(sr)
        if t < duration * 0.5:
            # Quiet sustained ambient pad
            val = 0.03 * math.sin(2.0 * math.pi * 220.0 * t)
        else:
            # 120 BPM (0.5s period) punchy kick drum + upper harmonic bed
            phase = t % 0.5
            env = math.exp(-phase / 0.055)
            kick = 0.78 * env * math.sin(2.0 * math.pi * (55.0 + 70.0 * env) * phase)
            pad = 0.12 * math.sin(2.0 * math.pi * 440.0 * t)
            val = max(-0.98, min(0.98, kick + pad))
        s16 = int(val * 32767.0)
        samples.append(s16)
        samples.append(s16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))


class TestSkillKit(unittest.TestCase):
    def test_all_python_files_parse_cleanly(self) -> None:
        py_files = list(REPO_ROOT.rglob("*.py"))
        self.assertGreaterEqual(len(py_files), 10)
        for p in py_files:
            src = p.read_text(encoding="utf-8")
            ast.parse(src, filename=str(p))

    def test_json_files_valid(self) -> None:
        for p in REPO_ROOT.rglob("*.json"):
            json.loads(p.read_text(encoding="utf-8"))

    def test_skill_frontmatter_and_relative_links(self) -> None:
        skill_md = SKILL_DIR / "SKILL.md"
        text = skill_md.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"), "SKILL.md must begin with YAML frontmatter")
        fm = text.split("---", 2)[1]
        self.assertIn("name: vinyl-turntable-mv", fm)
        self.assertIn("description:", fm)

        link_re = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
        md_paths = list(REPO_ROOT.rglob("*.md"))
        self.assertGreaterEqual(len(md_paths), 7)
        for md_path in md_paths:
            content = md_path.read_text(encoding="utf-8")
            for target in link_re.findall(content):
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                target_clean = target.split("#", 1)[0]
                resolved = (md_path.parent / target_clean).resolve()
                self.assertTrue(
                    resolved.exists(),
                    f"Broken link in {md_path.relative_to(REPO_ROOT)}: {target} -> {resolved}",
                )

    def test_vu_meter_baker_ballistics(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            wav_p = Path(td) / "synth.wav"
            write_synthetic_wav(wav_p, sr=22050, duration=6.0)
            res = vu_meter_baker.analyze_wav_vu(wav_p, frame_start=1, frame_end=180, fps=30.0, n_bars=16)
            self.assertEqual(len(res["frames"]), 180)
            self.assertEqual(len(res["bar_matrix"]), 16)

            quiet_avg = sum(res["bar_counts"][10:80]) / 70.0
            loud_avg = sum(res["bar_counts"][100:170]) / 70.0
            self.assertGreater(
                loud_avg,
                quiet_avg + 4.0,
                f"Expected loud chorus bars ({loud_avg:.2f}) >> quiet verse bars ({quiet_avg:.2f})",
            )
            for row in res["bar_matrix"]:
                for v in row:
                    self.assertGreaterEqual(v, 0.0)
                    self.assertLessEqual(v, 1.0)

    def test_beats_analyzer_if_scipy_available(self) -> None:
        try:
            import analyze_beats
        except ImportError:
            self.skipTest("numpy/scipy not installed in current interpreter")
        with tempfile.TemporaryDirectory() as td:
            wav_p = Path(td) / "click_120.wav"
            # Generate 8 seconds of pure 120 BPM kicks
            sr = 22050
            n = sr * 8
            buf = []
            for i in range(n):
                t = i / float(sr)
                ph = t % 0.5
                env = math.exp(-ph / 0.03)
                v = 0.85 * env * math.sin(2.0 * math.pi * 80.0 * ph)
                s16 = int(max(-0.98, min(0.98, v)) * 32767.0)
                buf.append(s16)
            with wave.open(str(wav_p), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(sr)
                wf.writeframes(struct.pack(f"<{len(buf)}h", *buf))

            res = analyze_beats.analyze_beats(wav_p)
            self.assertAlmostEqual(res["bpm"], 120.0, delta=3.0)
            self.assertGreaterEqual(res["beat_count"], 12)

    def test_extract_3band_energy_and_farm_helpers(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            wav_p = td_p / "synth_3band.wav"
            write_synthetic_wav(wav_p, sr=22050, duration=6.0)
            energy, beats = extract_3band_energy.analyze_3band_wav(wav_p, fps=30)
            self.assertEqual(energy["n_frames"], 180)
            for band in ("rms", "bass", "mid", "vocal", "high", "onset_flux"):
                self.assertEqual(len(energy[band]), 180)
                self.assertTrue(all(0.0 <= v <= 1.0 for v in energy[band]))
            self.assertGreater(sum(energy["bass"][100:170]), sum(energy["bass"][10:80]) + 10.0)
            self.assertGreaterEqual(beats["beat_count"], 5)

            # Verify farm frame scanner & micro-batch chunker enforce <= 120 frames
            missing = cloud_microbatch_farm.scan_missing_frames(td_p, 1, 250)
            self.assertEqual(len(missing), 250)
            chunks = cloud_microbatch_farm.chunk_frames(missing, 200)
            self.assertTrue(all(len(c) <= 120 for c in chunks))

    def test_social_covers_and_subtitles_if_pil_available(self) -> None:
        try:
            from PIL import Image
            import make_social_covers
            import master_with_subtitles
        except ImportError:
            self.skipTest("Pillow/numpy not installed in current interpreter")
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            hero = td_p / "hero.png"
            Image.new("RGB", (640, 360), (24, 18, 22)).save(hero)
            im_3x4 = make_social_covers.build_vertical_cover(
                hero_path=hero, strip_paths=[hero, hero, hero], strip_labels=["I", "II", "III"],
                artist="ARTIST", song_line1="MIDNIGHT", song_line2="MELODY", tagline="LIVE", badge="2K MV",
            )
            self.assertEqual(im_3x4.size, (1242, 1656))
            im_4x3 = make_social_covers.build_horizontal_4x3_cover(
                hero_path=hero, artist="ARTIST", song_full="MIDNIGHT MELODY", tagline="LIVE", badge="2K MV", framed=True,
            )
            self.assertEqual(im_4x3.size, (1920, 1440))

            srt_p = td_p / "sample.srt"
            srt_p.write_text("1\n00:00:02,500 --> 00:00:05,000\nHello World\n", encoding="utf-8")
            cues = master_with_subtitles.parse_srt(srt_p, offset_sec=-1.0)
            self.assertEqual(len(cues), 1)
            self.assertAlmostEqual(cues[0].start_sec, 1.5, places=3)
            ass_txt = master_with_subtitles.build_ass_text(cues)
            self.assertIn("Hello World", ass_txt)

            # Verify 2K commercial promo exporter enforces exact 2560x1440 & compact KB budget
            import export_promo_2k

            grid_im = export_promo_2k.compose_2x2_grid(
                [hero, hero, hero, hero],
                width=2560,
                height=1440,
                labels=["A", "B", "C", "D"],
            )
            self.assertEqual(grid_im.size, (2560, 1440))
            out_jpg = td_p / "promo_2k.jpg"
            meta = export_promo_2k.encode_commercial_jpeg(grid_im, out_jpg, max_kb=350)
            self.assertEqual((meta["width"], meta["height"]), (2560, 1440))
            self.assertLessEqual(meta["kb"], 350.0)
            self.assertTrue(meta["progressive"])

    def test_privacy_and_no_hardcoded_local_paths(self) -> None:
        forbidden = [
            re.compile(r"[A-Za-z]:\\_All_Project", re.IGNORECASE),
            re.compile(r"C:\\Users\\", re.IGNORECASE),
            re.compile(r"192\.168\.\d+\.\d+"),
            re.compile(r"\bpc-a\b", re.IGNORECASE),
            re.compile(r"@gmail\.com", re.IGNORECASE),
            re.compile(r"王力宏"),
            re.compile(r"蔡琴"),
            re.compile(r"Tsai\s+Chin", re.IGNORECASE),
            re.compile(r"陈桂珠"),
            re.compile(r"Harutoshi\s+Noda", re.IGNORECASE),
            re.compile(r"你不要那样看着我的眼睛"),
            re.compile(r"dont-look-at-my-eyes", re.IGNORECASE),
            re.compile(r"SiuYee", re.IGNORECASE),
            re.compile(r"E:\\DevTools", re.IGNORECASE),
        ]
        for ext in ("*.py", "*.md", "*.sh", "*.json"):
            for p in REPO_ROOT.rglob(ext):
                if p.resolve() == Path(__file__).resolve():
                    continue
                content = p.read_text(encoding="utf-8")
                for rx in forbidden:
                    self.assertIsNone(
                        rx.search(content),
                        f"Forbidden hardcoded/private pattern {rx.pattern!r} found in {p.relative_to(REPO_ROOT)}",
                    )


if __name__ == "__main__":
    unittest.main(verbosity=2)
