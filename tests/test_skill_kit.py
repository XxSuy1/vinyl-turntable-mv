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
        for md_path in (skill_md, REPO_ROOT / "README.md", REPO_ROOT / "README.zh-CN.md"):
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

    def test_privacy_and_no_hardcoded_local_paths(self) -> None:
        forbidden = [
            re.compile(r"[A-Za-z]:\\_All_Project", re.IGNORECASE),
            re.compile(r"C:\\Users\\", re.IGNORECASE),
            re.compile(r"192\.168\.\d+\.\d+"),
            re.compile(r"\bpc-a\b", re.IGNORECASE),
            re.compile(r"@gmail\.com", re.IGNORECASE),
            re.compile(r"王力宏"),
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
