"""
features_np.py -- NumPy reference feature pipeline for Module 2, Mission 3.

Implements the exact 6-step recipe from README Section 5 and doorbell_board_starter/features.h:
    1. Whole frames only: k*hop .. k*hop + win - 1
    2. Symmetric Hann window: np.hanning(win)
    3. Zero-pad to nfft (power of 2 >= win), rfft, P[k] = |X[k]|^2 / nfft
    4. HTK mel filterbank triangles from 20 Hz to fs/2
    5. Log floor: 10 * log10(max(band, 1e-10))
    6. Optional orthonormal DCT-II keeping the first `mfcc` coefficients

Usage:
    python features_np.py              # Validate on Team 5 clips & save class spectrogram plot
"""
from __future__ import annotations

import os
from functools import lru_cache

import numpy as np

import settings


def hz_to_mel(f: np.ndarray | float) -> np.ndarray | float:
    """Convert frequency in Hz to HTK mel scale."""
    return 2595.0 * np.log10(1.0 + np.asarray(f, dtype=np.float64) / 700.0)


def mel_to_hz(m: np.ndarray | float) -> np.ndarray | float:
    """Convert HTK mel scale to frequency in Hz."""
    return 700.0 * (np.power(10.0, np.asarray(m, dtype=np.float64) / 2595.0) - 1.0)


@lru_cache(maxsize=32)
def mel_filterbank(fs: int, nfft: int, mels: int, fmin: float = 20.0) -> np.ndarray:
    """Build (mels, nfft//2 + 1) HTK mel triangular filterbank matching features.h."""
    nb = nfft // 2 + 1
    m0 = float(hz_to_mel(fmin))
    m1 = float(hz_to_mel(fs / 2.0))
    edges = mel_to_hz(np.linspace(m0, m1, mels + 2))
    freqs = np.arange(nb, dtype=np.float64) * (fs / float(nfft))

    fb = np.zeros((mels, nb), dtype=np.float64)
    for m in range(mels):
        lo, ce, hi = edges[m], edges[m + 1], edges[m + 2]
        rising = (freqs > lo) & (freqs <= ce)
        falling = (freqs > ce) & (freqs < hi)
        if ce > lo:
            fb[m, rising] = (freqs[rising] - lo) / (ce - lo)
        if hi > ce:
            fb[m, falling] = (hi - freqs[falling]) / (hi - ce)
    return fb


@lru_cache(maxsize=32)
def dct_matrix(mels: int, mfcc: int) -> np.ndarray:
    """Orthonormal DCT-II matrix of shape (mfcc, mels) matching features.h."""
    q = np.arange(mfcc, dtype=np.float64)[:, None]
    m = np.arange(mels, dtype=np.float64)[None, :]
    scale = np.where(q == 0, np.sqrt(1.0 / mels), np.sqrt(2.0 / mels))
    return scale * np.cos(np.pi * q * (2.0 * m + 1.0) / (2.0 * mels))


def _validate_cfg(win: int, hop: int, nfft: int, mels: int, mfcc: int) -> None:
    if nfft < 16 or nfft > 2048 or (nfft & (nfft - 1)) != 0:
        raise ValueError(f"nfft must be a power of 2 in [16, 2048], got {nfft}")
    if win < 2 or win > nfft:
        raise ValueError(f"win must satisfy 2 <= win <= nfft ({nfft}), got {win}")
    if hop < 1:
        raise ValueError(f"hop must be >= 1, got {hop}")
    if mels < 1 or mels > 128:
        raise ValueError(f"mels must be in [1, 128], got {mels}")
    if mfcc < 0 or mfcc > mels:
        raise ValueError(f"mfcc must be in [0, mels ({mels})], got {mfcc}")


def features(
    x: np.ndarray,
    fs: int = settings.FS,
    win: int = settings.WIN,
    hop: int = settings.HOP,
    nfft: int = settings.NFFT,
    mels: int = settings.MELS,
    mfcc: int = settings.MFCC,
) -> np.ndarray:
    """
    Compute log-mel or MFCC features from 1-D audio x.

    Returns array of shape (n_frames, mfcc if mfcc > 0 else mels), dtype float32.
    """
    _validate_cfg(win, hop, nfft, mels, mfcc)
    sig = np.asarray(x, dtype=np.float64).ravel()
    out_dim = mfcc if mfcc > 0 else mels
    if sig.size < win:
        return np.zeros((0, out_dim), dtype=np.float32)

    n_frames = 1 + (sig.size - win) // hop
    # Strided framing (whole frames only)
    idx = np.arange(win)[None, :] + (np.arange(n_frames) * hop)[:, None]
    frames = sig[idx] * np.hanning(win)[None, :]

    spec = np.fft.rfft(frames, n=nfft, axis=1)
    power = (spec.real * spec.real + spec.imag * spec.imag) / float(nfft)

    fb = mel_filterbank(fs, nfft, mels)
    mel_energies = power @ fb.T
    log_mel = 10.0 * np.log10(np.maximum(mel_energies, 1e-10))

    if mfcc == 0:
        return log_mel.astype(np.float32)

    dct = dct_matrix(mels, mfcc)
    return (log_mel @ dct.T).astype(np.float32)


def plot_class_spectrograms(
    team: int = settings.TEAM,
    fs: int = settings.FS,
    antialias: bool = settings.ANTIALIAS,
    win: int = settings.WIN,
    hop: int = settings.HOP,
    nfft: int = settings.NFFT,
    mels: int = settings.MELS,
    out_path: str | None = None,
) -> str:
    """Plot one 1-second clip per class (log-mel spectrogram) and save to plots/."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from team_audio import CLASSES, CLIPS_PER_CLASS, get_clip

    if out_path is None:
        out_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "plots",
            "mission3",
            "mission3_numpy_logmel_classes.png",
        )
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    specs = []
    for c_idx in range(len(CLASSES)):
        clip_id = c_idx * CLIPS_PER_CLASS
        x = get_clip(team, clip_id, fs=fs, antialias=antialias)
        specs.append(features(x, fs=fs, win=win, hop=hop, nfft=nfft, mels=mels, mfcc=0))

    vmin = min(float(s.min()) for s in specs)
    vmax = max(float(s.max()) for s in specs)

    fig, axes = plt.subplots(2, 3, figsize=(13, 7), sharex=True, sharey=True, constrained_layout=True)
    im = None
    for ax, lab, spec in zip(axes.ravel(), CLASSES, specs):
        im = ax.imshow(
            spec.T,
            origin="lower",
            aspect="auto",
            extent=[0.0, 1.0, 0, mels],
            vmin=vmin,
            vmax=vmax,
            cmap="magma",
        )
        ax.set_title(f"Class: {lab} (min={spec.min():.1f}, max={spec.max():.1f} dB)")
        ax.set_xlabel("Time (s)")
        ax.set_ylabel("Mel band")

    if im is not None:
        cbar = fig.colorbar(im, ax=axes.ravel().tolist(), shrink=0.92)
        cbar.set_label("Log-mel energy (dB)")
    fig.suptitle(
        f"Team {team} ({settings.TEAM_NAME}) -- NumPy Log-Mel Features per Class "
        f"(fs={fs} Hz, win={win}, hop={hop}, nfft={nfft}, mels={mels})",
        fontsize=12,
    )
    fig.savefig(out_path, dpi=160)
    plt.close(fig)
    return out_path


if __name__ == "__main__":
    from team_audio import clip_list, get_clip

    out = plot_class_spectrograms()
    clips = clip_list(settings.TEAM)
    sample_feat = features(get_clip(settings.TEAM, 0, fs=settings.FS, antialias=settings.ANTIALIAS))
    print(f"Team {settings.TEAM}: {len(clips)} clips; single-clip feature shape={sample_feat.shape}")
    print(f"Saved class spectrograms to {out}")
