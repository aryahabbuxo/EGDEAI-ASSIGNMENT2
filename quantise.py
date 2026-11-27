"""
quantise.py -- Sample quantisation, dequantisation, packing, unpacking, and SQNR.

Follows the exact Module 2 README specification so Python and the ESP32-S3
sketch see bit-identical integer samples and matching float32 dequantised values:

    q    = clip(round(x / S * (2**(b-1) - 1)), -2**(b-1), 2**(b-1) - 1)
    xhat = q * S / (2**(b-1) - 1)

Formats:
    f32 : little-endian float32 (<f4)
    i16 : little-endian signed 16-bit integer (<i2), q in [-32768, 32767], qmax = 32767
    i8  : signed 8-bit integer (int8),               q in [-128, 127],     qmax = 127
"""
from __future__ import annotations

import numpy as np

_SPEC = {
    "i16": (16, np.dtype("<i2"), -32768, 32767),
    "i8": (8, np.dtype(np.int8), -128, 127),
}


def quantise(x: np.ndarray, fmt: str = "i16", scale: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
    """Quantise float audio x into integer codes q and float32 reconstructed xhat."""
    x_arr = np.asarray(x, dtype=np.float64)
    if fmt == "f32":
        f32 = x_arr.astype(np.float32)
        return f32, f32.copy()
    if fmt not in _SPEC:
        raise ValueError(f"Unsupported fmt {fmt!r}; expected 'f32', 'i16', or 'i8'")
    if scale <= 0:
        raise ValueError("scale must be positive")
    _, dtype, qmin, qmax = _SPEC[fmt]
    q = np.clip(np.round(x_arr / float(scale) * qmax), qmin, qmax).astype(dtype)
    xhat = dequantise(q, fmt=fmt, scale=scale)
    return q, xhat


def dequantise(q: np.ndarray, fmt: str = "i16", scale: float = 1.0) -> np.ndarray:
    """Dequantise packed integer/float samples identically to doorbell_board_starter.ino."""
    if fmt == "f32":
        return np.asarray(q, dtype=np.float32)
    if fmt not in _SPEC:
        raise ValueError(f"Unsupported fmt {fmt!r}; expected 'f32', 'i16', or 'i8'")
    _, _, _, qmax = _SPEC[fmt]
    qmax_inv = np.float32(1.0 / float(qmax))
    return (np.asarray(q, dtype=np.float32) * qmax_inv) * np.float32(scale)


def pack_q(q: np.ndarray, fmt: str = "i16") -> bytes:
    """Serialise an already-quantised array to little-endian wire bytes."""
    if fmt == "f32":
        return np.asarray(q, dtype="<f4").tobytes()
    if fmt not in _SPEC:
        raise ValueError(f"Unsupported fmt {fmt!r}")
    _, dtype, _, _ = _SPEC[fmt]
    return np.asarray(q, dtype=dtype).tobytes()


def pack(x: np.ndarray, fmt: str = "i16", scale: float = 1.0) -> bytes:
    """Quantise float samples x and pack directly to little-endian wire bytes."""
    q, _ = quantise(x, fmt=fmt, scale=scale)
    return pack_q(q, fmt=fmt)


def unpack(payload: bytes, fmt: str = "i16", scale: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
    """Unpack little-endian wire bytes into (q, xhat)."""
    if fmt == "f32":
        q = np.frombuffer(payload, dtype="<f4").copy()
        return q, q.copy()
    if fmt not in _SPEC:
        raise ValueError(f"Unsupported fmt {fmt!r}")
    _, dtype, _, _ = _SPEC[fmt]
    q = np.frombuffer(payload, dtype=dtype).copy()
    xhat = dequantise(q, fmt=fmt, scale=scale)
    return q, xhat


def sqnr_db(x: np.ndarray, xhat: np.ndarray) -> float:
    """Signal-to-Quantisation-Noise Ratio in dB: 10*log10(E[x^2] / E[(x-xhat)^2])."""
    x64 = np.asarray(x, dtype=np.float64)
    err64 = x64 - np.asarray(xhat, dtype=np.float64)
    sig_pow = float(np.mean(x64 * x64))
    err_pow = float(np.mean(err64 * err64))
    if err_pow == 0.0:
        return float("inf")
    if sig_pow == 0.0:
        return float("-inf")
    return float(10.0 * np.log10(sig_pow / err_pow))
