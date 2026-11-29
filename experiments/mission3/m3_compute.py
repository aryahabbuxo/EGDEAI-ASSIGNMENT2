"""
m3_compute.py -- Arya Habbu's end-to-end Mission 3 verification & board runner.

Supports three modes:
    python -m experiments.mission3.m3_compute verify
        Offline end-to-end verification (no hardware required):
        - Compiles C++ starter & fast features.h harnesses with g++
        - Tests NumPy features() vs both C++ binaries on ALL 144 Team 5 clips
          across i16, i8, f32 and configs (baseline, 25ms/10ms, 13 MFCCs, 8 kHz)
        - Verifies worst-case error <= 0.05 dB everywhere
        - Benchmarks laptop C++ compute_us before vs after & saves CSVs + plots

    python -m experiments.mission3.m3_compute sim
        Runs the full board-streaming workflow (starter vs fast lag, speed sweep,
        25ms/10ms, 13 MFCCs) against tools.sim_board.SimBoard (backed by the
        compiled C++ features.h binaries) and writes results/mission3/m3_sim_<date>.csv.

    python -m experiments.mission3.m3_compute board --port COM12 [--com-port COM11] [--phase starter|fast|all]
        Runs the live ESP32-S3 Mission 3 experiments (Friday & Saturday board slots),
        compares returned board features against NumPy on the exact same quantised
        samples (asserting <= 0.05 dB), sweeps speed with feat=False/True, tests
        25ms/10ms and 13 MFCCs, and saves timestamped CSVs & plots.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import os
import subprocess
import sys
import tempfile
import time
from typing import Any

import numpy as np

import features_np
import quantise
import settings
from team_audio import CLASSES, CLIPS_PER_CLASS, clip_list, get_clip

_ROOT = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(_ROOT))
_RESULTS_DIR = os.path.join(_REPO_ROOT, "results", "mission3")
_PLOTS_DIR = os.path.join(_REPO_ROOT, "plots", "mission3")
_TOOLS_DIR = os.path.join(_REPO_ROOT, "tools")


def _today_tag() -> str:
    return dt.datetime.now().strftime("%Y%m%d_%H%M%S")


def compile_cpp_harnesses() -> tuple[str, str]:
    """Compile starter and fast C++ feature harnesses via g++ (cross-platform, no -I shadowing)."""
    src = os.path.join(_TOOLS_DIR, "bench_features.cpp")
    ext = ".exe" if sys.platform == "win32" else ""
    starter_exe = os.path.join(_TOOLS_DIR, "bench_starter" + ext)
    fast_exe = os.path.join(_TOOLS_DIR, "bench_fast" + ext)
    base = ["g++", "-O2", "-std=c++17", "-D_USE_MATH_DEFINES"]
    if sys.platform == "win32":
        base.append("-static")
    subprocess.run(base + ["-DUSE_STARTER_FEATURES", src, "-o", starter_exe], check=True)
    subprocess.run(base + [src, "-o", fast_exe], check=True)
    return starter_exe, fast_exe


def run_cpp_binary(
    exe_path: str,
    xhat: np.ndarray,
    fs: int,
    win: int,
    hop: int,
    nfft: int,
    mels: int,
    mfcc: int,
    repeats: int = 1,
    clip_samples: int = 0,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Run compiled C++ FeaturePipeline on float32 xhat and return (features, timing_meta)."""
    out_dim = mfcc if mfcc > 0 else mels
    with tempfile.TemporaryDirectory() as td:
        in_p = os.path.join(td, "in.bin")
        out_p = os.path.join(td, "out.bin")
        np.asarray(xhat, dtype="<f4").tofile(in_p)
        proc = subprocess.run(
            [
                exe_path,
                "--in", in_p, "--out", out_p,
                "--fs", str(fs), "--win", str(win), "--hop", str(hop),
                "--nfft", str(nfft), "--mels", str(mels), "--mfcc", str(mfcc),
                "--repeats", str(repeats), "--clip-samples", str(clip_samples),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        meta = json.loads(proc.stdout.strip())
        n_frames = int(meta["n_frames"])
        feats = np.fromfile(out_p, dtype="<f4").reshape(n_frames, out_dim)
    return feats, meta


def _write_csv(path: str, rows: list[dict[str, Any]]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not rows:
        return
    fieldnames = list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def _concat_team_clips(
    team: int,
    fs: int,
    antialias: bool,
    fmt: str,
    scale: float,
    limit_clips: int | None = None,
) -> tuple[bytes, np.ndarray, list[tuple[int, str]]]:
    """Load clips, quantise + pack each, and return (payload, concatenated_xhat, clips)."""
    clips = clip_list(team)
    if limit_clips is not None:
        clips = clips[:limit_clips]
    payloads = []
    xhats = []
    for cid, _lab in clips:
        x = get_clip(team, cid, fs=fs, antialias=antialias)
        q, xhat = quantise.quantise(x, fmt=fmt, scale=scale)
        payloads.append(quantise.pack_q(q, fmt=fmt))
        xhats.append(xhat)
    return b"".join(payloads), np.concatenate(xhats), clips


def _plot_diff_and_speedup(
    verify_rows: list[dict[str, Any]],
    bench_rows: list[dict[str, Any]],
    per_band_max: np.ndarray,
    per_band_mean: np.ndarray,
) -> tuple[str, str]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    os.makedirs(_PLOTS_DIR, exist_ok=True)

    # 1. Per-band diff across all 144 clips (baseline fast vs NumPy)
    p1 = os.path.join(_PLOTS_DIR, "mission3_cpp_vs_numpy_diff.png")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.5), constrained_layout=True)
    bands = np.arange(len(per_band_max))
    ax1.bar(bands, per_band_max, label="Worst |C++ - NumPy|", alpha=0.85, color="#1f77b4")
    ax1.plot(bands, per_band_mean, label="Mean |C++ - NumPy|", color="#ff7f0e", linewidth=1.8)
    ax1.axhline(0.05, color="red", linestyle="--", linewidth=1.2, label="0.05 dB tolerance")
    ax1.set_title("Fast C++ vs NumPy (All 144 Clips, Quantised i16)")
    ax1.set_xlabel("Mel band index")
    ax1.set_ylabel("Absolute difference (dB)")
    ax1.set_yscale("log")
    ax1.legend()
    ax1.grid(True, alpha=0.3)

    names = [r["config"] + "\n(" + r["fmt"] + ")" for r in verify_rows]
    fast_max = [r["fast_max_abs_diff_db"] for r in verify_rows]
    ax2.bar(np.arange(len(names)), fast_max, color="#2ca02c")
    ax2.axhline(0.05, color="red", linestyle="--", linewidth=1.2, label="0.05 dB limit")
    ax2.set_xticks(np.arange(len(names)))
    ax2.set_xticklabels(names, rotation=20, ha="right", fontsize=8)
    ax2.set_ylabel("Worst-case |C++ - NumPy| (dB)")
    ax2.set_title("Worst Error Across Configurations")
    ax2.legend()
    ax2.grid(True, alpha=0.3, axis="y")
    fig.savefig(p1, dpi=160)
    plt.close(fig)

    # 2. Speedup & return bandwidth comparison
    p2 = os.path.join(_PLOTS_DIR, "mission3_speedup_and_bandwidth.png")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.5), constrained_layout=True)
    cfgs = [r["config"] for r in bench_rows]
    x = np.arange(len(cfgs))
    w = 0.35
    ax1.bar(x - w / 2, [r["starter_avg_us"] for r in bench_rows], w, label="Starter DFT", color="#d62728")
    ax1.bar(x + w / 2, [r["fast_avg_us"] for r in bench_rows], w, label="Fast Radix-2 FFT + Sparse Mel", color="#2ca02c")
    ax1.set_xticks(x)
    ax1.set_xticklabels(cfgs, rotation=15, ha="right", fontsize=8)
    ax1.set_yscale("log")
    ax1.set_ylabel("Laptop C++ compute time per frame (us)")
    ax1.set_title("Compute Speedup (Laptop C++ Reference)")
    ax1.legend()
    ax1.grid(True, alpha=0.3, axis="y")

    ax2.bar(x, [r["bytes_per_s_back"] for r in bench_rows], color="#9467bd")
    ax2.axhline(11520, color="orange", linestyle="--", label="115,200 baud UART cap (11,520 B/s)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(cfgs, rotation=15, ha="right", fontsize=8)
    ax2.set_ylabel("Feature stream back (bytes/s)")
    ax2.set_title("Feature Return Bandwidth by Config")
    ax2.legend()
    ax2.grid(True, alpha=0.3, axis="y")
    fig.savefig(p2, dpi=160)
    plt.close(fig)
    return p1, p2


def cmd_verify(repeats: int = 3) -> int:
    """Run complete offline verification of NumPy and C++ features.h."""
    tag = _today_tag()
    print("[1/4] Generating Team 5 class spectrograms...")
    spec_plot = features_np.plot_class_spectrograms()
    print(f"      Saved {spec_plot}")

    print("[2/4] Compiling starter and fast C++ harnesses with g++...")
    starter_exe, fast_exe = compile_cpp_harnesses()

    print("[3/4] Verifying C++ vs NumPy on all 144 Team 5 clips across configs & formats...")
    verify_rows: list[dict[str, Any]] = []
    baseline_per_band_max = None
    baseline_per_band_mean = None

    test_cases = [
        ("baseline_mel40", "i16", 1.0),
        ("baseline_mel40", "i8", 1.0),
        ("baseline_mel40", "i8", 0.35),
        ("baseline_mel40", "f32", 1.0),
        ("hop10ms_mel40", "i16", 1.0),
        ("mfcc13", "i16", 1.0),
        ("fs8k_mel40", "i16", 1.0),
    ]

    for cfg_name, fmt, scale in test_cases:
        cfg = settings.ALT_CONFIGS[cfg_name]
        fs = int(cfg["fs"])
        antialias = bool(cfg["antialias"])
        win = int(cfg["win"])
        hop = int(cfg["hop"])
        nfft = int(cfg["nfft"])
        mels = int(cfg["mels"])
        mfcc = int(cfg["mfcc"])

        # Concatenate frame-by-frame per clip (matching independent clip evaluation)
        np_all = []
        xhat_clips = []
        for cid, _lab in clip_list(settings.TEAM):
            x = get_clip(settings.TEAM, cid, fs=fs, antialias=antialias)
            _, xhat = quantise.quantise(x, fmt=fmt, scale=scale)
            xhat_clips.append(xhat)
            np_all.append(features_np.features(xhat, fs=fs, win=win, hop=hop, nfft=nfft, mels=mels, mfcc=mfcc))
        np_feats = np.concatenate(np_all, axis=0)

        # Evaluate C++ across all 144 clips in one batched invocation using --clip-samples=fs
        xhat_all = np.concatenate(xhat_clips)
        starter_feats, _ = run_cpp_binary(
            starter_exe, xhat_all, fs, win, hop, nfft, mels, mfcc, repeats=1, clip_samples=fs
        )
        fast_feats, _ = run_cpp_binary(
            fast_exe, xhat_all, fs, win, hop, nfft, mels, mfcc, repeats=1, clip_samples=fs
        )

        diff_starter = np.abs(starter_feats - np_feats)
        diff_fast = np.abs(fast_feats - np_feats)
        diff_fast_vs_starter = np.abs(fast_feats - starter_feats)

        s_max = float(diff_starter.max())
        f_max = float(diff_fast.max())
        f_mean = float(diff_fast.mean())
        fs_max = float(diff_fast_vs_starter.max())

        if cfg_name == "baseline_mel40" and fmt == "i16" and scale == 1.0:
            baseline_per_band_max = diff_fast.max(axis=0)
            baseline_per_band_mean = diff_fast.mean(axis=0)

        passed = f_max <= 0.05 and s_max <= 0.05
        verify_rows.append({
            "config": cfg_name,
            "fmt": fmt,
            "scale": scale,
            "frames": int(np_feats.shape[0]),
            "out_dim": int(np_feats.shape[1]),
            "starter_max_abs_diff_db": round(s_max, 7),
            "fast_max_abs_diff_db": round(f_max, 7),
            "fast_mean_abs_diff_db": round(f_mean, 7),
            "fast_vs_starter_max_db": round(fs_max, 7),
            "within_0_05_db": passed,
        })
        status = "PASS" if passed else "FAIL"
        print(
            f"      {cfg_name:15s} fmt={fmt:3s} scale={scale:<4} "
            f"frames={np_feats.shape[0]:5d} fast_max_diff={f_max:.6f} dB ({status})"
        )

    print("[4/4] Benchmarking starter vs fast C++ compute time and bandwidth...")
    bench_rows: list[dict[str, Any]] = []
    # Use 10 seconds of audio (10 clips concatenated) for stable timing
    for cfg_name in ("baseline_mel40", "hop10ms_mel40", "mfcc13", "fs8k_mel40"):
        cfg = settings.ALT_CONFIGS[cfg_name]
        fs = int(cfg["fs"])
        win = int(cfg["win"])
        hop = int(cfg["hop"])
        nfft = int(cfg["nfft"])
        mels = int(cfg["mels"])
        mfcc = int(cfg["mfcc"])
        _, xhat_10s, _ = _concat_team_clips(settings.TEAM, fs, True, "i16", 1.0, limit_clips=10)
        _, meta_s = run_cpp_binary(starter_exe, xhat_10s, fs, win, hop, nfft, mels, mfcc, repeats=repeats)
        _, meta_f = run_cpp_binary(fast_exe, xhat_10s, fs, win, hop, nfft, mels, mfcc, repeats=repeats * 20)
        out_dim = mfcc if mfcc > 0 else mels
        fps = fs / float(hop)
        bw_back = settings.feature_bytes_per_second(fs=fs, hop=hop, out_dim=out_dim)
        speedup = meta_s["avg_us"] / max(meta_f["avg_us"], 1e-9)
        bench_rows.append({
            "config": cfg_name,
            "fs": fs,
            "win": win,
            "hop": hop,
            "nfft": nfft,
            "out_dim": out_dim,
            "frame_budget_us": round(1_000_000.0 / fps, 1),
            "fps": round(fps, 1),
            "wire_bytes_per_frame": settings.feature_frame_wire_bytes(out_dim),
            "bytes_per_s_back": round(bw_back, 1),
            "starter_avg_us": round(meta_s["avg_us"], 2),
            "fast_avg_us": round(meta_f["avg_us"], 2),
            "laptop_speedup_x": round(speedup, 1),
        })
        print(
            f"      {cfg_name:15s} starter={meta_s['avg_us']:8.2f} us  fast={meta_f['avg_us']:6.2f} us  "
            f"speedup={speedup:6.1f}x  back={bw_back:7.1f} B/s"
        )

    csv_v = os.path.join(_RESULTS_DIR, f"m3_offline_verify_{tag}.csv")
    csv_b = os.path.join(_RESULTS_DIR, f"m3_offline_bench_{tag}.csv")
    _write_csv(csv_v, verify_rows)
    _write_csv(csv_b, bench_rows)
    p1, p2 = _plot_diff_and_speedup(verify_rows, bench_rows, baseline_per_band_max, baseline_per_band_mean)
    print(f"\nSaved verification CSV: {csv_v}")
    print(f"Saved benchmark CSV:    {csv_b}")
    print(f"Saved plots:            {p1}, {p2}")
    failed = [r for r in verify_rows if not r["within_0_05_db"]]
    if failed:
        raise RuntimeError(f"{len(failed)} verification check(s) exceeded 0.05 dB; see {csv_v}")
    return 0


def _settle(b, quiet_s: float = 2.0, max_s: float = 240.0) -> None:
    """Wait until the board stops sending (it is still computing an earlier stream), then clear the line.

    If a stream outruns the board, stream() returns without the summary while the board keeps
    sending feature frames. Starting the next command then reads those bytes instead of READY.
    We read and discard until the line is silent for quiet_s, then flush.
    """
    ser = getattr(b, "ser", None)
    if ser is None:                      # SimBoard has no serial line
        return
    old = ser.timeout
    ser.timeout = 0.2
    t0 = last = time.monotonic()
    try:
        while time.monotonic() - t0 < max_s:
            if ser.read(4096):
                last = time.monotonic()
            elif time.monotonic() - last >= quiet_s:
                break
        ser.reset_input_buffer()
    finally:
        ser.timeout = old


def _stream_settled(b, payload: bytes, **kw) -> dict[str, Any]:
    """b.stream(), then let the board finish if it fell behind, so the next run starts clean."""
    r = b.stream(payload, **kw)
    if not r["board"]:
        print("      no summary: the board fell behind; waiting for it to finish before the next run")
        _settle(b)
    return r


def _wait_for_board_ready(board_factory, port_name: str, timeout_s: float = 90.0) -> Any:
    """Poll PING until the board exits a slow starter run and returns to text mode."""
    deadline = time.monotonic() + timeout_s
    warned = False
    while True:
        b = None
        try:
            b = board_factory(port_name)
            if b.ping():
                # Earlier PINGs sent while the board was busy are answered all at once when it
                # finishes; those extra PONG lines would be read as the reply to STREAM.
                time.sleep(0.5)
                if getattr(b, "ser", None) is not None:
                    b.ser.reset_input_buffer()
                return b
        except (TimeoutError, OSError):
            pass
        if b is not None:
            try:
                b.close()
            except Exception:
                pass
        if time.monotonic() >= deadline:
            raise TimeoutError(
                f"Board on {port_name} stayed busy for {timeout_s:.0f}s; press RST and re-run."
            )
        if not warned:
            print(
                f"      Board still finishing previous stream; polling {port_name} "
                f"(up to {timeout_s:.0f}s, or press RST)..."
            )
            warned = True
        time.sleep(2.0)


def _compare_board_features(got: np.ndarray, frame_nums: np.ndarray, np_ref: np.ndarray) -> tuple[float | None, str]:
    """Safely compare board features against NumPy even if frames were dropped."""
    if got.size == 0:
        return None, "no features returned"
    if len(frame_nums) == len(np_ref) and got.shape == np_ref.shape:
        return float(np.abs(got - np_ref).max()), "ok"
    valid = (frame_nums >= 0) & (frame_nums < len(np_ref))
    if not np.any(valid):
        return None, f"frame index mismatch (got {got.shape}, expected {np_ref.shape})"
    diff = float(np.abs(got[valid] - np_ref[frame_nums[valid]]).max())
    return diff, f"partial frames ({int(np.sum(valid))}/{len(np_ref)})"


def _run_board_suite(
    board_factory,
    mode_label: str,
    phase: str = "all",
    usb_port: str = "SIM_USB",
    com_port: str | None = None,
    wait_timeout_s: float = 90.0,
) -> int:
    """Shared board-runner logic used by both `sim` and `board` subcommands."""
    tag = _today_tag()
    rows: list[dict[str, Any]] = []
    failures: list[str] = []

    # 10-second stream (first 10 clips) for starter / fast latency checks
    payload_10s, xhat_10s, _ = _concat_team_clips(
        settings.TEAM, settings.FS, settings.ANTIALIAS, settings.FMT, settings.SCALE, limit_clips=10
    )

    if phase in ("starter", "all") and mode_label == "sim":
        b = board_factory(usb_port, variant="starter")
        r = b.stream(
            payload_10s, fs=settings.FS, fmt=settings.FMT, scale=settings.SCALE,
            win=settings.WIN, hop=settings.HOP, nfft=settings.NFFT,
            mels=settings.MELS, mfcc=settings.MFCC, feat=True, store="none",
            speed=1.0, samples_per_packet=settings.SAMPLES_PER_PACKET,
        )
        b.close()
        board = r["board"] or {}
        note = "ok" if r["board"] else "no summary: the board fell behind"
        rows.append({
            "mode": mode_label, "phase": "starter_10s", "port": usb_port,
            "config": "baseline_mel40", "feat": True, "speed": 1.0,
            "avg_us": int(r["compute_us"].mean()) if len(r["compute_us"]) else 0,
            "max_us": int(r["compute_us"].max()) if len(r["compute_us"]) else 0,
            "lag_end_s": round(float(r["lag_s"][-1]), 4) if len(r["lag_s"]) else 0.0,
            "frames_got": len(r["frame_numbers"]),
            "lost_features": r["lost_features"],
            "seq_gaps": board.get("seq_gaps", ""),
            "bad_crc": board.get("bad_crc", ""),
            "uart_errors": board.get("uart_errors", ""),
            "max_diff_db": "n/a",
            "within_0_05_db": "n/a",
            "note": note,
        })

    if phase in ("starter", "all") and mode_label == "board":
        ports = [p for p in (usb_port, com_port) if p]
        for idx, port_name in enumerate(ports):
            try:
                b = _wait_for_board_ready(board_factory, port_name, timeout_s=wait_timeout_s) if idx > 0 else board_factory(port_name)
            except Exception as e:
                failures.append(f"starter_10s on {port_name}: could not reach the board ({e!r})")
                continue
            try:
                r = b.stream(
                    payload_10s, fs=settings.FS, fmt=settings.FMT, scale=settings.SCALE,
                    win=settings.WIN, hop=settings.HOP, nfft=settings.NFFT,
                    mels=settings.MELS, mfcc=settings.MFCC, feat=True, store="none",
                    speed=1.0, samples_per_packet=settings.SAMPLES_PER_PACKET,
                )
            except Exception as e:
                failures.append(f"starter_10s on {port_name}: {e!r}")
                b.close()
                continue
            b.close()
            board = r["board"] or {}
            note = "ok" if r["board"] else "no summary: the board fell behind"
            if not r["board"]:
                print(f"      [{port_name}] {note} (got {len(r['frame_numbers'])}/{r['expected_features']} frames)")
            rows.append({
                "mode": mode_label, "phase": "starter_10s", "port": port_name,
                "config": "baseline_mel40", "feat": True, "speed": 1.0,
                "avg_us": int(r["compute_us"].mean()) if len(r["compute_us"]) else 0,
                "max_us": int(r["compute_us"].max()) if len(r["compute_us"]) else 0,
                "lag_end_s": round(float(r["lag_s"][-1]), 4) if len(r["lag_s"]) else 0.0,
                "frames_got": len(r["frame_numbers"]),
                "lost_features": r["lost_features"],
                "seq_gaps": board.get("seq_gaps", ""),
                "bad_crc": board.get("bad_crc", ""),
                "uart_errors": board.get("uart_errors", ""),
                "max_diff_db": "n/a",
                "within_0_05_db": "n/a",
                "note": note,
            })

    if phase in ("fast", "all"):
        if mode_label == "sim":
            b = board_factory(usb_port, variant="fast")
        elif phase == "all":
            # the slow starter run may still be computing: wait for it before streaming again
            b = _wait_for_board_ready(board_factory, usb_port, timeout_s=wait_timeout_s)
        else:
            b = board_factory(usb_port)
        try:
            # A. 0.05 dB accuracy check on same quantised samples + baseline timing
            r = _stream_settled(b,
                payload_10s, fs=settings.FS, fmt=settings.FMT, scale=settings.SCALE,
                win=settings.WIN, hop=settings.HOP, nfft=settings.NFFT,
                mels=settings.MELS, mfcc=settings.MFCC, feat=True, store="none",
                speed=1.0, samples_per_packet=settings.SAMPLES_PER_PACKET,
            )
            np_ref = features_np.features(
                xhat_10s, fs=settings.FS, win=settings.WIN, hop=settings.HOP,
                nfft=settings.NFFT, mels=settings.MELS, mfcc=settings.MFCC,
            )
            max_diff, diff_note = _compare_board_features(r["features"], r["frame_numbers"], np_ref)
            board = r["board"] or {}
            note = diff_note if r["board"] else f"no summary: the board fell behind ({diff_note})"
            passed = max_diff is not None and max_diff <= 0.05
            if not passed:
                failures.append(f"fast_accuracy_10s check failed: max_diff={max_diff}, note={note}")
            rows.append({
                "mode": mode_label, "phase": "fast_accuracy_10s", "port": usb_port,
                "config": "baseline_mel40", "feat": True, "speed": 1.0,
                "avg_us": int(r["compute_us"].mean()) if len(r["compute_us"]) else 0,
                "max_us": int(r["compute_us"].max()) if len(r["compute_us"]) else 0,
                "lag_end_s": round(float(r["lag_s"][-1]), 4) if len(r["lag_s"]) else 0.0,
                "frames_got": len(r["frame_numbers"]),
                "lost_features": r["lost_features"],
                "seq_gaps": board.get("seq_gaps", ""),
                "bad_crc": board.get("bad_crc", ""),
                "uart_errors": board.get("uart_errors", ""),
                "max_diff_db": round(max_diff, 6) if max_diff is not None else "n/a",
                "within_0_05_db": passed,
                "note": note,
            })

            # B. Speed sweep with feat=False and feat=True
            for feat_on in (False, True):
                for spd in (1.0, 2.0, 4.0, 8.0, 16.0, 0.0):
                    rs = _stream_settled(b,
                        payload_10s, fs=settings.FS, fmt=settings.FMT, scale=settings.SCALE,
                        win=settings.WIN, hop=settings.HOP, nfft=settings.NFFT,
                        mels=settings.MELS, mfcc=settings.MFCC, feat=feat_on, store="none",
                        speed=spd, samples_per_packet=settings.SAMPLES_PER_PACKET,
                    )
                    bs = rs["board"] or {}
                    s_note = "ok" if rs["board"] else "no summary: the board fell behind"
                    rows.append({
                        "mode": mode_label, "phase": "speed_sweep", "port": usb_port,
                        "config": "baseline_mel40", "feat": feat_on, "speed": spd,
                        "avg_us": int(rs["compute_us"].mean()) if len(rs["compute_us"]) else 0,
                        "max_us": int(rs["compute_us"].max()) if len(rs["compute_us"]) else 0,
                        "lag_end_s": round(float(rs["lag_s"][-1]), 4) if len(rs["lag_s"]) else 0.0,
                        "frames_got": len(rs["frame_numbers"]),
                        "lost_features": rs["lost_features"],
                        "seq_gaps": bs.get("seq_gaps", ""),
                        "bad_crc": bs.get("bad_crc", ""),
                        "uart_errors": bs.get("uart_errors", ""),
                        "max_diff_db": "n/a",
                        "within_0_05_db": "n/a",
                        "note": s_note,
                    })

            # C. Alternative feature configs: win 25ms / hop 10ms, and 13 MFCCs
            for cfg_name in ("hop10ms_mel40", "mfcc13"):
                cfg = settings.ALT_CONFIGS[cfg_name]
                ra = _stream_settled(b,
                    payload_10s, fs=int(cfg["fs"]), fmt=str(cfg["fmt"]), scale=float(cfg["scale"]),
                    win=int(cfg["win"]), hop=int(cfg["hop"]), nfft=int(cfg["nfft"]),
                    mels=int(cfg["mels"]), mfcc=int(cfg["mfcc"]), feat=True, store="none",
                    speed=1.0, samples_per_packet=settings.SAMPLES_PER_PACKET,
                )
                np_alt = features_np.features(
                    xhat_10s, fs=int(cfg["fs"]), win=int(cfg["win"]), hop=int(cfg["hop"]),
                    nfft=int(cfg["nfft"]), mels=int(cfg["mels"]), mfcc=int(cfg["mfcc"]),
                )
                alt_diff, alt_note = _compare_board_features(ra["features"], ra["frame_numbers"], np_alt)
                ba = ra["board"] or {}
                note = alt_note if ra["board"] else f"no summary: the board fell behind ({alt_note})"
                alt_passed = alt_diff is not None and alt_diff <= 0.05
                if not alt_passed:
                    failures.append(f"{cfg_name} check failed: max_diff={alt_diff}, note={note}")
                rows.append({
                    "mode": mode_label, "phase": "alt_config", "port": usb_port,
                    "config": cfg_name, "feat": True, "speed": 1.0,
                    "avg_us": int(ra["compute_us"].mean()) if len(ra["compute_us"]) else 0,
                    "max_us": int(ra["compute_us"].max()) if len(ra["compute_us"]) else 0,
                    "lag_end_s": round(float(ra["lag_s"][-1]), 4) if len(ra["lag_s"]) else 0.0,
                    "frames_got": len(ra["frame_numbers"]),
                    "lost_features": ra["lost_features"],
                    "seq_gaps": ba.get("seq_gaps", ""),
                    "bad_crc": ba.get("bad_crc", ""),
                    "uart_errors": ba.get("uart_errors", ""),
                    "max_diff_db": round(alt_diff, 6) if alt_diff is not None else "n/a",
                    "within_0_05_db": alt_passed,
                    "note": note,
                })
        except Exception as e:
            failures.append(f"fast phase stopped early: {e!r} (finished runs are saved)")
        finally:
            b.close()

    out_csv = os.path.join(_RESULTS_DIR, f"m3_{mode_label}_{tag}.csv")
    _write_csv(out_csv, rows)
    plot_path = _plot_board_timing(rows, mode_label, tag)
    print(f"Saved {mode_label} results ({len(rows)} runs) to {out_csv}")
    if plot_path:
        print(f"Saved {mode_label} timing plot to {plot_path}")
    if failures:
        raise RuntimeError(f"Board run saved to {out_csv}, but checks failed: " + "; ".join(failures))
    return 0


def _plot_board_timing(rows: list[dict[str, Any]], mode_label: str, tag: str) -> str | None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    sweep = [r for r in rows if r["phase"] == "speed_sweep"]
    if not sweep:
        return None
    os.makedirs(_PLOTS_DIR, exist_ok=True)
    out_p = os.path.join(_PLOTS_DIR, f"mission3_{mode_label}_timing_{tag}.png")
    fig, ax = plt.subplots(figsize=(8, 4.5), constrained_layout=True)
    for feat_val, label, color in ((False, "feat=False", "#1f77b4"), (True, "feat=True", "#2ca02c")):
        sub = [r for r in sweep if r["feat"] == feat_val and float(r["speed"]) > 0]
        if sub:
            ax.plot(
                [float(r["speed"]) for r in sub],
                [int(r["lost_features"]) for r in sub],
                marker="o",
                label=label,
                color=color,
            )
    ax.set_xlabel("Stream speed multiplier (x real time)")
    ax.set_ylabel("Lost features")
    ax.set_title(f"Mission 3 Speed Sweep ({mode_label}): feat=False vs feat=True")
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.savefig(out_p, dpi=160)
    plt.close(fig)
    return out_p


def cmd_sim() -> int:
    from tools.sim_board import SimBoard
    return _run_board_suite(lambda port, variant="fast": SimBoard(port=port, variant=variant), mode_label="sim", phase="all")


def cmd_board(usb_port: str | None, com_port: str | None, baud: int, phase: str) -> int:
    from board_link import Board
    target_usb = usb_port or settings.USB_PORT
    target_com = com_port or settings.COM_PORT
    if not target_usb and not target_com:
        raise SystemExit("Provide --port <PORT> (or set DOORBELL_USB_PORT). Run `python board_link.py ports`.")
    primary = target_usb or target_com
    assert primary is not None
    return _run_board_suite(
        lambda port: Board(port, baud=baud),
        mode_label="board",
        phase=phase,
        usb_port=primary,
        com_port=target_com if target_usb else None,
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("verify", help="Run full offline NumPy + C++ verification without hardware")
    v.add_argument("--repeats", type=int, default=3)
    sub.add_parser("sim", help="Run full streaming workflow against C++-backed SimBoard")
    b = sub.add_parser("board", help="Run Mission 3 experiments on physical ESP32-S3 hardware")
    b.add_argument("--port", help="Primary USB CDC port (e.g. COM12)")
    b.add_argument("--com-port", help="Optional UART/COM bridge port for dual-port starter comparison")
    b.add_argument("--baud", type=int, default=settings.BAUD)
    b.add_argument("--phase", choices=["starter", "fast", "all"], default="all")

    args = ap.parse_args()
    if args.cmd == "verify":
        return cmd_verify(repeats=args.repeats)
    if args.cmd == "sim":
        return cmd_sim()
    if args.cmd == "board":
        return cmd_board(args.port, args.com_port, args.baud, args.phase)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
