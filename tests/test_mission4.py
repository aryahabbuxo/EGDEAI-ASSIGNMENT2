"""
tests/test_mission4.py -- Offline verification suite for Anushka's Mission 4
(loss accounting, skip=(10, 11, 200) gap detection, frame labelling, and .npz schema).
"""
from __future__ import annotations

import os
import sys

import numpy as np

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import label as m4_label
from experiments.mission4 import m4_loss
import settings
from team_audio import CLASSES
from tools.sim_board import SimBoard


def test_mission4_prediction_math():
    pred = m4_loss.predict_stream_counts()
    assert pred["samples"] == 2_304_000
    assert pred["packets"] == 7_200
    assert pred["expected_features"] == 7_199


def test_label_frames_drops_straddling_and_preserves_classes(tmp_path):
    # Synthetic 144-clip continuous first_sample timeline
    n_frames = 7_199
    first = np.arange(n_frames, dtype=np.int64) * settings.HOP
    feats = np.arange(n_frames * settings.MELS, dtype=np.float32).reshape(n_frames, settings.MELS)

    res = m4_label.label_frames(feats, first)
    assert res["raw_frames"] == 7_199
    assert res["straddling_dropped"] == 143
    assert res["kept_frames"] == 7_056
    assert res["out_of_range_dropped"] == 0
    assert all(res["class_counts"][cls] == 1_176 for cls in CLASSES)

    out_npz = tmp_path / "team05_dataset.npz"
    m4_label.save_dataset(str(out_npz), res)
    summary = m4_label.inspect_dataset(str(out_npz))
    assert summary["shape"] == (7_056, 40)
    assert summary["total_frames"] == 7_056
    assert all(summary["class_counts"][cls] == 1_176 for cls in CLASSES)


def test_sim_board_mission4_full_144_and_skip_accounting():
    board = SimBoard(port="SIM_USB", variant="fast")
    try:
        rows, labelled = m4_loss.run_loss_accounting(board, "SIM_USB", save_npz_path=None)
    finally:
        board.close()

    base = rows[0]
    assert base["packets_sent"] == 7_200
    assert base["frames_ok"] == 7_201   # 7,200 data packets + 1 END frame
    assert base["seq_gaps"] == 0
    assert base["bad_crc"] == 0
    assert base["bad_crc_back"] == 0
    assert base["samples_rx"] == 2_304_000
    assert base["expected_features"] == 7_199
    assert base["received_features"] == 7_199
    assert base["lost_features"] == 0
    assert base["zero_loss"] is True

    assert labelled["kept_frames"] == 7_056
    assert labelled["straddling_dropped"] == 143

    skip = rows[1]
    assert skip["packets_sent"] == 7_197
    assert skip["seq_gaps"] == 3
    assert skip["bad_crc"] == 0
    assert skip["samples_rx"] == 2_303_040
    assert skip["lost_features"] == 3
    assert skip["post_gap_shift_samples"] == 960
    assert skip["tail_aligned"] == 0


def test_csv_export_handles_mixed_row_keys(tmp_path):
    board = SimBoard(port="SIM_USB", variant="fast")
    try:
        rows, _ = m4_loss.run_loss_accounting(board, "SIM_USB", save_npz_path=None)
    finally:
        board.close()
    csv_path = tmp_path / "m4_check.csv"
    m4_loss._write_csv(str(csv_path), rows)
    text = csv_path.read_text(encoding="utf-8")
    assert "post_gap_shift_samples" in text
    assert "tail_aligned" in text
