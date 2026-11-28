"""
tools/sim_board.py -- Protocol-accurate hardware-in-the-loop simulator for ESP32-S3.

Implements the same interface as board_link.Board (ping, info, set_baud, stream,
save, dump, crc, free, close) using the actual compiled C++ FeaturePipeline
binaries (tools/bench_fast.exe or tools/bench_starter.exe) so that m3_compute.py
can be exercised end-to-end without physical hardware.

NOTE: Simulated timings (compute_us, lag_s, bandwidth) model ESP32-S3 behavior
for pipeline testing ONLY and must never be reported as real board measurements.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import zlib

import numpy as np

import quantise
import settings

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _ensure_binary(variant: str) -> str:
    tools_dir = os.path.join(_ROOT, "tools")
    ext = ".exe" if sys.platform == "win32" else ""
    exe_name = ("bench_fast" if variant == "fast" else "bench_starter") + ext
    exe_path = os.path.join(tools_dir, exe_name)
    if os.path.exists(exe_path):
        return exe_path
    src = os.path.join(tools_dir, "bench_features.cpp")
    cmd = ["g++", "-O2", "-std=c++17", "-D_USE_MATH_DEFINES"]
    if sys.platform == "win32":
        cmd.append("-static")
    if variant != "fast":
        cmd.append("-DUSE_STARTER_FEATURES")
    cmd.extend([src, "-o", exe_path])
    subprocess.run(cmd, check=True)
    return exe_path


class SimBoard:
    """Drop-in simulator matching board_link.Board API for offline pipeline tests."""

    def __init__(self, port: str = "SIM_USB", baud: int = 921600, variant: str = "fast"):
        self.port = port
        self.baud = baud
        self.variant = variant
        self._is_uart = "COM" in port.upper() and "USB" not in port.upper()
        self._exe = _ensure_binary(variant)
        self._store = bytearray()
        self._store_where = "none"
        self._flash: bytes | None = None
        self._closed = False

    def close(self) -> None:
        self._closed = True

    def ping(self) -> bool:
        return True

    def info(self) -> dict:
        return {
            "cpu_mhz": 240,
            "heap_free": 320000,
            "heap_largest": 260000,
            "psram_size": 8388608,
            "psram_free": 8380000,
            "psram_largest": 8192000,
            "flash_chip": 16777216,
            "fs_total": 9830400,
            "fs_used": len(self._flash) if self._flash else 0,
            "stored": len(self._store),
            "where": self._store_where,
            "simulated": True,
        }

    def set_baud(self, rate: int) -> None:
        self.baud = rate

    def free(self) -> None:
        self._store.clear()
        self._store_where = "none"

    def save(self) -> dict:
        self._flash = bytes(self._store)
        return {
            "n": len(self._flash),
            "us": int(len(self._flash) * 2.5),
            "crc": zlib.crc32(self._flash),
        }

    def dump(self, where: str) -> bytes:
        if where in ("sram", "psram"):
            return bytes(self._store) if where == self._store_where else b""
        if where == "flash":
            return self._flash or b""
        raise RuntimeError("ERR where must be sram, psram or flash")

    def crc(self, where: str) -> dict:
        data = self.dump(where)
        return {"where": where, "n": len(data), "crc": zlib.crc32(data)}

    def stream(
        self,
        payload: bytes,
        fs: int,
        fmt: str = "i16",
        scale: float = 1.0,
        win: int = 480,
        hop: int = 320,
        nfft: int = 512,
        mels: int = 40,
        mfcc: int = 0,
        feat: bool = True,
        store: str = "none",
        max_bytes: int = 0,
        speed: float = 1.0,
        samples_per_packet: int = 320,
        skip: tuple = (),
    ) -> dict:
        bps = settings.bytes_per_sample(fmt)
        if len(payload) % bps:
            raise ValueError("payload length is not a whole number of samples")
        if samples_per_packet * bps > 4096:
            raise ValueError("a frame can carry at most 4096 bytes")

        step = samples_per_packet * bps
        n_packets_total = (len(payload) + step - 1) // step
        skip_set = set(skip)
        kept_chunks = []
        seq_gaps = 0
        last_seq = -1
        for seq in range(n_packets_total):
            if seq in skip_set:
                continue
            if last_seq >= 0 and seq != last_seq + 1:
                seq_gaps += seq - last_seq - 1
            last_seq = seq
            kept_chunks.append(payload[seq * step: (seq + 1) * step])

        rx_payload = b"".join(kept_chunks)
        n_samples = len(rx_payload) // bps

        if store != "none":
            cap = max_bytes or len(payload)
            self._store = bytearray(rx_payload[:cap])
            self._store_where = store
            store_full = int(len(rx_payload) > cap)
        else:
            self.free()
            store_full = 0

        dim = mfcc if mfcc > 0 else mels
        expected = 0 if (len(payload) // bps) < win or not feat else 1 + ((len(payload) // bps) - win) // hop

        if not feat or n_samples < win:
            feats = np.zeros((0, dim), dtype=np.float32)
            first = np.zeros((0,), dtype=np.int64)
            us = np.zeros((0,), dtype=np.int64)
            lag = np.zeros((0,), dtype=np.float64)
            n_frames = 0
        else:
            _, xhat = quantise.unpack(rx_payload, fmt=fmt, scale=scale)
            with tempfile.TemporaryDirectory() as td:
                in_p = os.path.join(td, "in.bin")
                out_p = os.path.join(td, "out.bin")
                xhat.astype("<f4").tofile(in_p)
                proc = subprocess.run(
                    [
                        self._exe,
                        "--in", in_p, "--out", out_p,
                        "--fs", str(fs), "--win", str(win), "--hop", str(hop),
                        "--nfft", str(nfft), "--mels", str(mels), "--mfcc", str(mfcc),
                        "--repeats", "1",
                    ],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                meta = json.loads(proc.stdout.strip())
                n_frames = int(meta["n_frames"])
                feats = np.fromfile(out_p, dtype="<f4").reshape(n_frames, dim)

            first = np.arange(n_frames, dtype=np.int64) * hop
            # Model realistic ESP32-S3 compute time (starter ~90ms vs fast ~0.4ms)
            est_board_us = 92000 if self.variant == "starter" else 420
            us = np.full(n_frames, est_board_us, dtype=np.int64)
            if speed > 0:
                frame_period = hop / (fs * speed)
                compute_s = est_board_us / 1e6
                if compute_s > frame_period:
                    lag = np.cumsum(np.full(n_frames, compute_s - frame_period))
                else:
                    lag = np.full(n_frames, compute_s + 0.0005)
            else:
                lag = np.array([])

        # Simulated link duration (without sleeping in real time)
        wire_bytes = len(rx_payload) + len(kept_chunks) * settings.PACKET_OVERHEAD_BYTES
        link_rate = (self.baud / 10.0) if self._is_uart else 600_000.0
        audio_s = (len(payload) // bps) / float(fs)
        send_s = max(wire_bytes / link_rate, audio_s / speed if speed > 0 else 0.0)

        board_summary = {
            "why": "end",
            "frames_ok": len(kept_chunks) + 1,   # like the sketch: data packets + the END frame
            "bad_crc": 0,
            "bad_len": 0,
            "seq_gaps": seq_gaps,
            "dup": 0,
            "samples": n_samples,
            "stored": len(self._store),
            "where": self._store_where,
            "store_full": store_full,
            "features": n_frames,
            "max_us": int(us.max()) if len(us) else 0,
            "avg_us": int(us.mean()) if len(us) else 0,
            "uart_errors": 0,
            "ms": int(round(send_s * 1000)),
        }
        return dict(
            features=feats,
            frame_numbers=np.arange(n_frames, dtype=np.int64),
            first_sample=first,
            compute_us=us,
            lag_s=lag,
            expected_features=expected,
            lost_features=expected - n_frames,
            bad_crc_back=0,
            packets_sent=len(kept_chunks),
            bytes_sent=len(payload),
            send_seconds=send_s,
            audio_seconds=audio_s,
            board=board_summary,
            ready={"fs": fs, "fmt": fmt, "win": win, "hop": hop, "nfft": nfft, "out": dim, "feat": int(feat)},
        )
