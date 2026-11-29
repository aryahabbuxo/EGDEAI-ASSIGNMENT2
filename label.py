"""
label.py -- Frame labelling and dataset builder for Team 5 ("Edgy") Mission 4.

Maps each feature frame's `first_sample` back to its source clip in
`team_audio.clip_list(team)`, drops frames that straddle two adjacent clips,
and writes `team05_dataset.npz` containing:
    features     : float32 array (N, D)
    label        : str array     (N,)
    label_id     : int32 array   (N,)
    clip_id      : int32 array   (N,)
    first_sample : int64 array   (N,)
"""
from __future__ import annotations

import argparse
import os
from collections import Counter
from typing import Any

import numpy as np

import settings
from team_audio import CLASSES, clip_list


def label_frames(
    features: np.ndarray,
    first_sample: np.ndarray,
    team: int = settings.TEAM,
    fs: int = settings.FS,
    win: int = settings.WIN,
    drop_straddling: bool = True,
) -> dict[str, Any]:
    """Assign clip_id and class label to each feature frame from first_sample.

    Frames whose [first_sample, first_sample + win - 1] window crosses a clip
    boundary (16,000-sample boundary at 16 kHz) mix two clips and are dropped
    when `drop_straddling=True`.
    """
    feats = np.asarray(features, dtype=np.float32)
    starts = np.asarray(first_sample, dtype=np.int64)
    if feats.shape[0] != starts.shape[0]:
        raise ValueError(
            f"Frame count mismatch: features has {feats.shape[0]}, first_sample has {starts.shape[0]}"
        )

    clips = clip_list(team)
    n_clips = len(clips)
    class_to_id = {name: idx for idx, name in enumerate(CLASSES)}

    keep_indices: list[int] = []
    out_labels: list[str] = []
    out_label_ids: list[int] = []
    out_clip_ids: list[int] = []
    straddling_dropped = 0
    out_of_range_dropped = 0

    for idx, s0_raw in enumerate(starts):
        s0 = int(s0_raw)
        s1 = s0 + win - 1
        c0 = s0 // fs
        c1 = s1 // fs
        if c0 < 0 or c0 >= n_clips:
            out_of_range_dropped += 1
            continue
        if c0 != c1:
            if drop_straddling:
                straddling_dropped += 1
                continue
        cid, lab = clips[c0]
        keep_indices.append(idx)
        out_labels.append(lab)
        out_label_ids.append(class_to_id[lab])
        out_clip_ids.append(cid)

    kept_feats = feats[keep_indices] if keep_indices else np.zeros((0, feats.shape[1]), dtype=np.float32)
    kept_starts = starts[keep_indices] if keep_indices else np.zeros((0,), dtype=np.int64)
    labels_arr = np.asarray(out_labels, dtype=str)
    label_ids_arr = np.asarray(out_label_ids, dtype=np.int32)
    clip_ids_arr = np.asarray(out_clip_ids, dtype=np.int32)

    return {
        "features": kept_feats,
        "label": labels_arr,
        "label_id": label_ids_arr,
        "clip_id": clip_ids_arr,
        "first_sample": kept_starts,
        "raw_frames": int(feats.shape[0]),
        "kept_frames": int(len(keep_indices)),
        "straddling_dropped": int(straddling_dropped),
        "out_of_range_dropped": int(out_of_range_dropped),
        "class_counts": summarize_labels(labels_arr),
    }


def summarize_labels(labels: np.ndarray) -> dict[str, int]:
    """Return ordered per-class frame counts across all 6 Team 5 classes."""
    counts = Counter(str(x) for x in labels)
    return {cls: int(counts.get(cls, 0)) for cls in CLASSES}


def save_dataset(
    out_path: str,
    labelled: dict[str, Any],
    fs: int = settings.FS,
    win: int = settings.WIN,
    hop: int = settings.HOP,
    nfft: int = settings.NFFT,
    mels: int = settings.MELS,
    mfcc: int = settings.MFCC,
    fmt: str = settings.FMT,
    scale: float = settings.SCALE,
) -> None:
    """Save labelled features and metadata to a compressed NumPy .npz archive."""
    np.savez_compressed(
        out_path,
        features=np.asarray(labelled["features"], dtype=np.float32),
        label=np.asarray(labelled["label"], dtype=str),
        label_id=np.asarray(labelled["label_id"], dtype=np.int32),
        clip_id=np.asarray(labelled["clip_id"], dtype=np.int32),
        first_sample=np.asarray(labelled["first_sample"], dtype=np.int64),
        classes=np.asarray(CLASSES, dtype=str),
        team=np.int32(settings.TEAM),
        fs=np.int32(fs),
        win=np.int32(win),
        hop=np.int32(hop),
        nfft=np.int32(nfft),
        mels=np.int32(mels),
        mfcc=np.int32(mfcc),
        fmt=np.asarray(fmt, dtype=str),
        scale=np.float32(scale),
    )


def inspect_dataset(path: str) -> dict[str, Any]:
    """Load an existing .npz dataset and return shape and per-class summary."""
    with np.load(path, allow_pickle=False) as d:
        labels = d["label"]
        return {
            "keys": list(d.files),
            "shape": tuple(d["features"].shape),
            "dtype": str(d["features"].dtype),
            "total_frames": int(labels.shape[0]),
            "class_counts": summarize_labels(labels),
        }


def _main() -> None:
    ap = argparse.ArgumentParser(description="Inspect a saved Mission 4 dataset (.npz).")
    ap.add_argument("dataset", nargs="?", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "team05_dataset.npz"), help="Path to .npz dataset")
    args = ap.parse_args()
    info = inspect_dataset(args.dataset)
    print(f"Dataset: {args.dataset}")
    print(f"Keys   : {info['keys']}")
    print(f"Shape  : {info['shape']} ({info['dtype']})")
    print(f"Frames : {info['total_frames']}")
    for cls, count in info["class_counts"].items():
        print(f"  {cls:10s}: {count}")


if __name__ == "__main__":
    _main()
