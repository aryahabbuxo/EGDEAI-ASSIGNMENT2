"""
settings.py -- Shared Team 5 ("Edgy") configuration for Module 2: The Doorbell's Ears.

Every script in team_05_module2 imports its baseline parameters from here so all
missions, records, and live runs use identical numbers.

Port names can be overridden via environment variables or CLI flags:
    DOORBELL_USB_PORT   (e.g. COM12 or /dev/ttyACM0)
    DOORBELL_COM_PORT   (e.g. COM11 or /dev/ttyUSB0)
"""
from __future__ import annotations

import os
from dataclasses import dataclass


TEAM: int = 5
TEAM_NAME: str = "Edgy"
OWNER_FEATURES: str = "Arya Habbu"

# --- Signal & Storage Baseline (Mission 2 / Team 5 Friday baseline) ---
FS: int = 16000
ANTIALIAS: bool = True
FMT: str = "i16"
SCALE: float = 1.0
STORE: str = "psram"

# --- Feature Extraction Baseline (Mission 3) ---
WIN: int = 480          # 30 ms at 16 kHz
HOP: int = 320          # 20 ms at 16 kHz (50 frames/s)
NFFT: int = 512
MELS: int = 40
MFCC: int = 0

# --- Link & Streaming Settings (Mission 1 & 4) ---
SAMPLES_PER_PACKET: int = 320   # 20 ms chunks at 16 kHz (640 B payload for i16)
PACKET_OVERHEAD_BYTES: int = 13 # 2 sync + 1 type + 4 seq + 2 len + 4 crc32
SPEED: float = 1.0              # 1.0 = real time
BAUD: int = 921600              # UART default; native USB ignores baud

# --- Ports (set via env or CLI --port / --com-port once board is attached) ---
USB_PORT: str | None = os.environ.get("DOORBELL_USB_PORT")
COM_PORT: str | None = os.environ.get("DOORBELL_COM_PORT")

# --- Alternative / Sweep Configurations Explored in Mission 3 ---
ALT_CONFIGS: dict[str, dict[str, int | str | float | bool]] = {
    "baseline_mel40": {
        "fs": 16000, "antialias": True, "fmt": "i16", "scale": 1.0,
        "win": 480, "hop": 320, "nfft": 512, "mels": 40, "mfcc": 0,
    },
    "hop10ms_mel40": {
        "fs": 16000, "antialias": True, "fmt": "i16", "scale": 1.0,
        "win": 400, "hop": 160, "nfft": 512, "mels": 40, "mfcc": 0,
    },
    "mfcc13": {
        "fs": 16000, "antialias": True, "fmt": "i16", "scale": 1.0,
        "win": 480, "hop": 320, "nfft": 512, "mels": 40, "mfcc": 13,
    },
    "fs8k_mel40": {
        "fs": 8000, "antialias": True, "fmt": "i16", "scale": 1.0,
        "win": 240, "hop": 160, "nfft": 256, "mels": 40, "mfcc": 0,
    },
}


@dataclass(frozen=True)
class FeatureConfig:
    fs: int = FS
    win: int = WIN
    hop: int = HOP
    nfft: int = NFFT
    mels: int = MELS
    mfcc: int = MFCC

    @property
    def out_dim(self) -> int:
        return self.mfcc if self.mfcc > 0 else self.mels

    @property
    def frame_budget_us(self) -> float:
        return 1_000_000.0 * self.hop / self.fs


def bytes_per_sample(fmt: str) -> int:
    mapping = {"f32": 4, "i16": 2, "i8": 1}
    if fmt not in mapping:
        raise ValueError(f"Unsupported fmt {fmt!r}; expected one of {tuple(mapping)}")
    return mapping[fmt]


def expected_frame_count(n_samples: int, win: int = WIN, hop: int = HOP) -> int:
    if n_samples < win:
        return 0
    return 1 + (n_samples - win) // hop


def feature_frame_wire_bytes(out_dim: int) -> int:
    """B5 5B + type(1) + seq(4) + len(2) + first_sample(4) + compute_us(4) + f32[out_dim] + crc(4)."""
    return 9 + 8 + 4 * out_dim + 4


def feature_bytes_per_second(fs: int = FS, hop: int = HOP, out_dim: int = MELS) -> float:
    return (fs / hop) * feature_frame_wire_bytes(out_dim)


def audio_wire_bytes_per_second(
    fs: int = FS,
    fmt: str = FMT,
    samples_per_packet: int = SAMPLES_PER_PACKET,
) -> float:
    bps = bytes_per_sample(fmt)
    payload = samples_per_packet * bps
    wire = payload + PACKET_OVERHEAD_BYTES
    return (fs / samples_per_packet) * wire
