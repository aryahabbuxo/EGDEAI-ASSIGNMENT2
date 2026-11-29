"""
tests/test_mission3.py -- Automated verification suite for Team 5 Module 2 setup & Arya's Mission 3.
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pytest
from scipy.fft import dct

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import features_np
from experiments.mission3 import m3_compute
import quantise
import settings
from team_audio import CLASSES, CLIPS_PER_CLASS, clip_list, get_clip
from tools.sim_board import SimBoard


def test_team5_audio_integrity():
    clips = clip_list(settings.TEAM)
    assert len(clips) == 144
    counts = {c: 0 for c in CLASSES}
    for _cid, lab in clips:
        counts[lab] += 1
    assert all(v == CLIPS_PER_CLASS for v in counts.values())

    x = get_clip(settings.TEAM, 0, fs=settings.FS, antialias=True)
    assert x.shape == (settings.FS,)
    assert x.dtype == np.float32
    assert float(np.max(np.abs(x))) <= 1.0


def test_quantise_roundtrip_and_sqnr():
    rng = np.random.default_rng(42)
    x = rng.uniform(-0.8, 0.8, size=1000).astype(np.float32)

    for fmt in ("i16", "i8", "f32"):
        q, _ = quantise.quantise(x, fmt=fmt, scale=1.0)
        blob = quantise.pack_q(q, fmt=fmt)
        q2, xhat = quantise.unpack(blob, fmt=fmt, scale=1.0)
        assert np.array_equal(q, q2)
        if fmt == "i16":
            assert quantise.sqnr_db(x, xhat) > 80.0
        elif fmt == "i8":
            assert 35.0 < quantise.sqnr_db(x, xhat) < 55.0


def test_features_np_edge_cases_and_dct_match():
    short = np.zeros(100, dtype=np.float32)
    assert features_np.features(short).shape == (0, 40)

    exact = np.ones(settings.WIN, dtype=np.float32) * 0.1
    f_mel = features_np.features(exact)
    assert f_mel.shape == (1, 40)

    f_mfcc = features_np.features(exact, mfcc=13)
    assert f_mfcc.shape == (1, 13)
    ref_mfcc = dct(f_mel.astype(np.float64), type=2, norm="ortho", axis=1)[:, :13]
    assert np.allclose(f_mfcc, ref_mfcc, atol=1e-4)


@pytest.mark.parametrize(
    "cfg_name,fmt,scale",
    [
        ("baseline_mel40", "i16", 1.0),
        ("baseline_mel40", "i8", 0.35),
        ("hop10ms_mel40", "i16", 1.0),
        ("mfcc13", "i16", 1.0),
        ("fs8k_mel40", "i16", 1.0),
    ],
)
def test_cpp_fast_and_starter_match_numpy_within_0_05_db(cfg_name, fmt, scale):
    starter_exe, fast_exe = m3_compute.compile_cpp_harnesses()
    cfg = settings.ALT_CONFIGS[cfg_name]
    fs = int(cfg["fs"])
    win = int(cfg["win"])
    hop = int(cfg["hop"])
    nfft = int(cfg["nfft"])
    mels = int(cfg["mels"])
    mfcc = int(cfg["mfcc"])

    # Test across one clip from each of the 6 classes
    for c_idx in range(len(CLASSES)):
        cid = c_idx * CLIPS_PER_CLASS
        x = get_clip(settings.TEAM, cid, fs=fs, antialias=bool(cfg["antialias"]))
        _, xhat = quantise.quantise(x, fmt=fmt, scale=scale)
        ref = features_np.features(xhat, fs=fs, win=win, hop=hop, nfft=nfft, mels=mels, mfcc=mfcc)
        fast_out, _ = m3_compute.run_cpp_binary(fast_exe, xhat, fs, win, hop, nfft, mels, mfcc)
        starter_out, _ = m3_compute.run_cpp_binary(starter_exe, xhat, fs, win, hop, nfft, mels, mfcc)

        assert fast_out.shape == ref.shape
        assert float(np.max(np.abs(fast_out - ref))) <= 0.05
        assert float(np.max(np.abs(starter_out - ref))) <= 0.05
        assert float(np.max(np.abs(fast_out - starter_out))) <= 0.05


def test_sim_board_end_to_end_and_skip_accounting():
    x = get_clip(settings.TEAM, 0, fs=settings.FS, antialias=True)
    q, xhat = quantise.quantise(x, fmt=settings.FMT, scale=settings.SCALE)
    payload = quantise.pack_q(q, fmt=settings.FMT)

    b = SimBoard(port="SIM_USB", variant="fast")
    assert b.ping()
    info = b.info()
    assert info["psram_size"] == 8388608

    # Clean stream
    r = b.stream(payload, fs=settings.FS, fmt=settings.FMT, scale=settings.SCALE,
                 win=settings.WIN, hop=settings.HOP, nfft=settings.NFFT,
                 mels=settings.MELS, mfcc=settings.MFCC, feat=True, store="psram",
                 speed=1.0, samples_per_packet=settings.SAMPLES_PER_PACKET)
    np_ref = features_np.features(xhat)
    assert r["lost_features"] == 0
    assert r["board"]["seq_gaps"] == 0
    assert float(np.max(np.abs(r["features"] - np_ref))) <= 0.05

    # Save & CRC check
    sv = b.save()
    assert sv["crc"] == b.crc("flash")["crc"]

    # Skip accounting check (50 packets in 1s at 320 samples/packet -> skip 3 packets)
    r_skip = b.stream(payload, fs=settings.FS, fmt=settings.FMT, scale=settings.SCALE,
                      feat=True, store="none", speed=1.0,
                      samples_per_packet=settings.SAMPLES_PER_PACKET, skip=(10, 11, 20))
    assert r_skip["board"]["seq_gaps"] == 3
    assert r_skip["packets_sent"] == 47
    b.close()


def test_starter_missing_board_summary_does_not_crash(tmp_path, monkeypatch):
    """If starter board times out before sending 'S' (board=None), log note and wait cleanly."""
    import csv
    monkeypatch.setattr(m3_compute, "_RESULTS_DIR", str(tmp_path))
    monkeypatch.setattr(m3_compute, "_PLOTS_DIR", str(tmp_path))

    ping_calls = {"n": 0}

    class FallingBehindBoard:
        def __init__(self, port):
            self.port = port

        def ping(self):
            ping_calls["n"] += 1
            return ping_calls["n"] >= 2

        def stream(self, *args, **kwargs):
            return {
                "features": np.zeros((10, 40), dtype=np.float32),
                "frame_numbers": np.arange(10, dtype=np.int64),
                "first_sample": np.arange(10, dtype=np.int64) * 320,
                "compute_us": np.full(10, 85000, dtype=np.int64),
                "lag_s": np.linspace(0.1, 0.8, 10),
                "expected_features": 499,
                "lost_features": 489,
                "board": None,
            }

        def close(self):
            pass

    monkeypatch.setattr(m3_compute.time, "sleep", lambda _s: None)
    rc = m3_compute._run_board_suite(
        FallingBehindBoard, mode_label="board", phase="starter",
        usb_port="COM_USB", com_port="COM_UART", wait_timeout_s=10.0,
    )
    assert rc == 0
    assert ping_calls["n"] >= 2
    csv_files = list(tmp_path.glob("m3_board_*.csv"))
    assert len(csv_files) == 1
    with open(csv_files[0], newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 2
    assert all(row["note"] == "no summary: the board fell behind" for row in rows)


def test_failed_accuracy_check_writes_csv_before_raising(tmp_path, monkeypatch):
    """If a board check exceeds 0.05 dB, all slot measurements must still be saved to CSV first."""
    import csv
    monkeypatch.setattr(m3_compute, "_RESULTS_DIR", str(tmp_path))
    monkeypatch.setattr(m3_compute, "_PLOTS_DIR", str(tmp_path))

    class CorruptedFastBoard(SimBoard):
        def stream(self, *args, **kwargs):
            res = super().stream(*args, **kwargs)
            if kwargs.get("feat", True) and len(res["features"]) > 0:
                res["features"] = res["features"] + 5.0
            return res

    with pytest.raises(RuntimeError, match="checks failed"):
        m3_compute._run_board_suite(
            lambda port, variant="fast": CorruptedFastBoard(port=port, variant=variant),
            mode_label="sim",
            phase="fast",
        )
    csv_files = list(tmp_path.glob("m3_sim_*.csv"))
    assert len(csv_files) == 1
    with open(csv_files[0], newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    # 1 accuracy row + 12 speed_sweep rows + 2 alt_config rows = 15 rows preserved
    assert len(rows) == 15
    assert rows[0]["within_0_05_db"] == "False"
