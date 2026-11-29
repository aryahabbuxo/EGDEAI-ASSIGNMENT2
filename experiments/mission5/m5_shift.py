"""
m5_shift.py -- Module 2, Mission 5: laptop against board (domain shift).

    python -m experiments.mission5.m5_shift board --port /dev/cu.usbmodem101
        Streams all 144 Team 5 clips once per setting with features on, at speed=1, and saves the
        board's raw feature frames to results/mission5/m5_board_<setting>.npz.

    python -m experiments.mission5.m5_shift analyse
        Offline, from those files:
        * laptop features: features_np.py on the ORIGINAL float32 clips (16 kHz, filter on;
          for the 8 kHz setting, 8 kHz clips with the filter on)
        * NumPy on the SAME quantised samples the board received
        * total difference  = board - laptop
          input part        = NumPy(quantised) - laptop   (quantisation; for 8 kHz also the missing filter)
          arithmetic part   = board - NumPy(quantised)
          reported as mean and worst |difference| in dB, overall, per band and per class,
          plus a class x band heat map for each setting
        * nearest-centroid classifier (classifier.py) trained on laptop features of two thirds of
          the clips, tested on the other third with laptop features and with board features
"""
from __future__ import annotations

import argparse
import csv
import json
import os
from dataclasses import dataclass

import numpy as np

import classifier
import features_np
import quantise
import settings
from team_audio import CLASSES, clip_list, get_clip

_ROOT = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(_ROOT))
_RESULTS = os.path.join(_REPO_ROOT, "results", "mission5")
_PLOTS = os.path.join(_REPO_ROOT, "plots", "mission5")


@dataclass(frozen=True)
class Setting:
    name: str
    fs: int
    antialias: bool          # filter used for the audio the board receives
    fmt: str
    scale: float
    win: int
    hop: int
    nfft: int
    mels: int = 40


_16K = dict(fs=16000, win=480, hop=320, nfft=512)
_8K = dict(fs=8000, win=240, hop=160, nfft=256)     # same 30 ms / 20 ms framing at 8 kHz
SETTINGS = [
    Setting("i16_S1", antialias=True, fmt="i16", scale=1.0, **_16K),
    Setting("i8_S1", antialias=True, fmt="i8", scale=1.0, **_16K),
    Setting("i8_S0.75", antialias=True, fmt="i8", scale=0.75, **_16K),
    Setting("i8_S0.5", antialias=True, fmt="i8", scale=0.5, **_16K),
    Setting("8k_nofilter_i16", antialias=False, fmt="i16", scale=1.0, **_8K),
]
SEED = 5


def _board_file(s: Setting) -> str:
    return os.path.join(_RESULTS, f"m5_board_{s.name}.npz")


def frames_per_clip(s: Setting) -> int:
    return 1 + (s.fs - s.win) // s.hop          # whole frames inside one 1 s clip


def quantised_clips(s: Setting) -> list[tuple[np.ndarray, np.ndarray]]:
    """(q, xhat) for every clip: the integer codes sent and the values the board reconstructs."""
    out = []
    for cid, _lab in clip_list(settings.TEAM):
        x = get_clip(settings.TEAM, cid, fs=s.fs, antialias=s.antialias)
        out.append(quantise.quantise(x, fmt=s.fmt, scale=s.scale))
    return out


def laptop_frames(s: Setting) -> np.ndarray:
    """Laptop reference: original float32 clips with the filter on, at the setting's sample rate."""
    rows = []
    for cid, _lab in clip_list(settings.TEAM):
        x = get_clip(settings.TEAM, cid, fs=s.fs, antialias=True)
        rows.append(features_np.features(x, s.fs, s.win, s.hop, s.nfft, s.mels, 0))
    return np.stack(rows)


def numpy_quantised_frames(s: Setting) -> np.ndarray:
    rows = [features_np.features(xhat, s.fs, s.win, s.hop, s.nfft, s.mels, 0) for _q, xhat in quantised_clips(s)]
    return np.stack(rows)


def board_frames(s: Setting) -> np.ndarray:
    """Board frames that lie wholly inside one clip, arranged (clips, frames_per_clip, mels)."""
    d = np.load(_board_file(s))
    by_start = {int(f): i for i, f in enumerate(d["first_sample"])}
    n, k = len(clip_list(settings.TEAM)), frames_per_clip(s)
    idx = np.empty((n, k), dtype=np.int64)
    for c in range(n):
        for j in range(k):
            start = c * s.fs + j * s.hop
            if start not in by_start:
                raise RuntimeError(f"{s.name}: board frame starting at sample {start} is missing")
            idx[c, j] = by_start[start]
    return d["features"][idx].astype(np.float64)


# ------------------------------------------------------------------ board
def run_board(port: str, names: list[str] | None) -> None:
    from board_link import Board

    os.makedirs(_RESULTS, exist_ok=True)
    for s in SETTINGS:
        if names and s.name not in names:
            continue
        q = np.concatenate([q for q, _ in quantised_clips(s)])
        payload = quantise.pack_q(q, fmt=s.fmt)
        b = Board(port, baud=settings.BAUD)
        try:
            r = b.stream(payload, fs=s.fs, fmt=s.fmt, scale=s.scale, win=s.win, hop=s.hop, nfft=s.nfft,
                         mels=s.mels, mfcc=0, feat=True, store="none", speed=1.0,
                         samples_per_packet=settings.SAMPLES_PER_PACKET)
        finally:
            b.close()
        bd = r["board"] or {}
        zero = (bd.get("seq_gaps") == 0 and bd.get("bad_crc") == 0 and r["bad_crc_back"] == 0
                and r["lost_features"] == 0 and bd.get("frames_ok") == r["packets_sent"] + 1)
        np.savez_compressed(_board_file(s), features=r["features"], first_sample=r["first_sample"],
                            compute_us=r["compute_us"], summary=json.dumps(bd),
                            packets_sent=r["packets_sent"], expected_features=r["expected_features"],
                            lost_features=r["lost_features"], bad_crc_back=r["bad_crc_back"])
        print(f"[{s.name}] packets={r['packets_sent']} frames_ok={bd.get('frames_ok')} seq_gaps={bd.get('seq_gaps')} "
              f"bad_crc={bd.get('bad_crc')} bad_crc_back={r['bad_crc_back']} features={len(r['features'])}/"
              f"{r['expected_features']} avg_us={bd.get('avg_us')} zero_loss={zero}")


# ------------------------------------------------------------------ analysis
def _stats(d: np.ndarray, labels: np.ndarray) -> dict:
    a = np.abs(d)                                      # (clips, frames, mels)
    per_band_mean = a.mean(axis=(0, 1))
    per_band_max = a.max(axis=(0, 1))
    per_class_mean = np.array([a[labels == c].mean() for c in CLASSES])
    per_class_max = np.array([a[labels == c].max() for c in CLASSES])
    heat = np.stack([a[labels == c].mean(axis=(0, 1)) for c in CLASSES])   # (classes, mels)
    return dict(mean=float(a.mean()), worst=float(a.max()), signed_mean=float(d.mean()),
                per_band_mean=per_band_mean, per_band_max=per_band_max,
                per_class_mean=per_class_mean, per_class_max=per_class_max, heat=heat)


def _heatmaps(results: dict[str, dict]) -> str:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    names = list(results)
    fig, axes = plt.subplots(len(names), 1, figsize=(11, 2.4 * len(names)), constrained_layout=True)
    for ax, n in zip(np.atleast_1d(axes), names):
        heat = results[n]["total"]["heat"]
        im = ax.imshow(heat, aspect="auto", cmap="viridis", vmin=0, vmax=float(heat.max()))  # own scale per setting
        ax.set_yticks(range(len(CLASSES)), CLASSES)
        ax.set_title(f"{n}: mean |board - laptop| per class and mel band (dB)", fontsize=10)
        fig.colorbar(im, ax=ax, label="dB")
    np.atleast_1d(axes)[-1].set_xlabel("mel band (0 = lowest)")
    os.makedirs(_PLOTS, exist_ok=True)
    path = os.path.join(_PLOTS, "m5_diff_heatmaps.png")
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def analyse() -> None:
    clips = clip_list(settings.TEAM)
    labels = np.array([lab for _cid, lab in clips])
    train, test = classifier.split_clips(labels, seed=SEED)
    results: dict[str, dict] = {}
    laptop_cache: dict[tuple, np.ndarray] = {}

    summary_rows, band_rows, class_rows, clf_rows = [], [], [], []
    for s in SETTINGS:
        if not os.path.exists(_board_file(s)):
            print(f"[{s.name}] no board file, skipped")
            continue
        key = (s.fs, s.win, s.hop, s.nfft, s.mels)
        if key not in laptop_cache:
            laptop_cache[key] = laptop_frames(s)
        lap = laptop_cache[key].astype(np.float64)
        npq = numpy_quantised_frames(s).astype(np.float64)
        brd = board_frames(s)
        r = {"total": _stats(brd - lap, labels), "quant": _stats(npq - lap, labels), "arith": _stats(brd - npq, labels)}
        results[s.name] = r

        # classifier: trained on laptop features only, tested on laptop and on board features
        v_lap, v_brd = classifier.clip_vectors(lap), classifier.clip_vectors(brd)
        model = classifier.NearestCentroid().fit(v_lap[train], labels[train])
        acc_lap = classifier.accuracy(labels[test], model.predict(v_lap[test]))
        acc_brd = classifier.accuracy(labels[test], model.predict(v_brd[test]))
        acc_brd_train = classifier.accuracy(labels[train], model.predict(v_brd[train]))
        clf_rows.append(dict(setting=s.name, train_clips=len(train), test_clips=len(test),
                             test_acc_laptop=round(acc_lap, 4), test_acc_board=round(acc_brd, 4),
                             board_acc_on_training_clips=round(acc_brd_train, 4), seed=SEED))

        summary_rows.append(dict(
            setting=s.name, fs=s.fs, filter_on_board_audio=s.antialias, fmt=s.fmt, scale=s.scale,
            frames_compared=int(brd.shape[0] * brd.shape[1]),
            total_mean_db=round(r["total"]["mean"], 4), total_worst_db=round(r["total"]["worst"], 4),
            total_signed_mean_db=round(r["total"]["signed_mean"], 4),
            input_mean_db=round(r["quant"]["mean"], 4), input_worst_db=round(r["quant"]["worst"], 4),
            arith_mean_db=round(r["arith"]["mean"], 6), arith_worst_db=round(r["arith"]["worst"], 6),
            test_acc_laptop=round(acc_lap, 4), test_acc_board=round(acc_brd, 4)))
        for b in range(s.mels):
            band_rows.append(dict(setting=s.name, band=b,
                                  total_mean_db=round(float(r["total"]["per_band_mean"][b]), 4),
                                  total_worst_db=round(float(r["total"]["per_band_max"][b]), 4),
                                  input_mean_db=round(float(r["quant"]["per_band_mean"][b]), 4),
                                  arith_worst_db=round(float(r["arith"]["per_band_max"][b]), 6)))
        for i, c in enumerate(CLASSES):
            class_rows.append(dict(setting=s.name, cls=c,
                                   total_mean_db=round(float(r["total"]["per_class_mean"][i]), 4),
                                   total_worst_db=round(float(r["total"]["per_class_max"][i]), 4)))
        print(f"[{s.name}] board-laptop mean {r['total']['mean']:.3f} dB worst {r['total']['worst']:.2f} dB | "
              f"input part mean {r['quant']['mean']:.3f} | arithmetic worst {r['arith']['worst']:.6f} dB | "
              f"accuracy laptop {acc_lap:.3f} board {acc_brd:.3f}")

    def write(name: str, rows: list[dict]) -> None:
        if not rows:
            return
        with open(os.path.join(_RESULTS, name), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)

    write("m5_summary.csv", summary_rows)
    write("m5_per_band.csv", band_rows)
    write("m5_per_class.csv", class_rows)
    write("m5_classifier.csv", clf_rows)
    if results:
        print(f"[plot] {_heatmaps(results)}")
    print(f"[split] train clips={len(train)} test clips={len(test)} (seed {SEED}, stratified)")


def _main() -> None:
    ap = argparse.ArgumentParser(description="Team 5 Mission 5: laptop against board.")
    sub = ap.add_subparsers(dest="mode", required=True)
    b = sub.add_parser("board", help="stream every setting to the board and save its features")
    b.add_argument("--port", default=settings.USB_PORT, required=settings.USB_PORT is None)
    b.add_argument("--only", nargs="*", help="run only these setting names")
    sub.add_parser("analyse", help="compare board, laptop and NumPy features and run the classifier")
    a = ap.parse_args()
    if a.mode == "board":
        run_board(a.port, a.only)
    else:
        analyse()


if __name__ == "__main__":
    _main()
