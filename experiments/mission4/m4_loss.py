"""
m4_loss.py -- Anushka Phookan's Mission 4 ("Nothing lost") runner & loss accounting.

Modes:
    python -m experiments.mission4.m4_loss sim
        Offline end-to-end check using tools.sim_board.SimBoard:
        - Verifies predicted counts for all 144 Team 5 clips (2,304,000 samples,
          7,200 packets, 7,199 continuous frames)
        - Runs the skip=(10, 11, 200) drop-detection test and demonstrates the
          960-sample first_sample shift when gaps are not compensated
        - Labels frames via label.py (dropping 143 boundary-straddling frames ->
          7,056 frames = 1,176 per class) and writes results/mission4/m4_sim_<ts>.csv

    python -m experiments.mission4.m4_loss board --port <USB_PORT> [--com-port <COM_PORT>] [--baud 921600]
        Live ESP32-S3 Saturday evening board slot:
        - Streams all 144 clips at speed=1.0, checks all loss counters
        - Saves data/team05_dataset.npz via label.py
        - Runs skip=(10, 11, 200) to verify gap accounting and label-shift fix
        - Sweeps speed on USB and COM to find fastest zero-loss speed per port
        - Writes results/mission4/m4_board_<ts>.csv
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import os
from typing import Any

import numpy as np

import label as m4_label
import quantise
import settings
from team_audio import clip_list, get_clip

_ROOT = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(_ROOT))
_RESULTS_DIR = os.path.join(_REPO_ROOT, "results", "mission4")

DEFAULT_SKIP = (10, 11, 200)
USB_SPEED_SWEEP = [1.0, 2.0, 4.0, 8.0, 16.0, 0.0]
COM_SPEED_SWEEP = [1.0, 2.0, 3.0, 4.0, 6.0, 8.0, 0.0]


def _timestamp() -> str:
    return dt.datetime.now().strftime("%Y%m%d_%H%M%S")


def _write_csv(path: str, rows: list[dict[str, Any]]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not rows:
        return
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, restval="")
        writer.writeheader()
        writer.writerows(rows)


def build_team_payload(
    team: int = settings.TEAM,
    fs: int = settings.FS,
    antialias: bool = settings.ANTIALIAS,
    fmt: str = settings.FMT,
    scale: float = settings.SCALE,
    max_clips: int | None = None,
) -> tuple[bytes, int]:
    """Quantise and pack all (or first `max_clips`) Team 5 clips into one payload."""
    clips = clip_list(team)
    if max_clips is not None:
        clips = clips[:max_clips]
    chunks: list[np.ndarray] = []
    for cid, _lab in clips:
        x = get_clip(team, cid, fs=fs, antialias=antialias)
        q, _ = quantise.quantise(x, fmt=fmt, scale=scale)
        chunks.append(q)
    all_q = np.concatenate(chunks)
    payload = quantise.pack_q(all_q, fmt=fmt)
    return payload, int(all_q.size)


def predict_stream_counts(
    n_samples: int = 144 * settings.FS,
    samples_per_packet: int = settings.SAMPLES_PER_PACKET,
    win: int = settings.WIN,
    hop: int = settings.HOP,
) -> dict[str, int]:
    """Compute exact predicted sample, packet, and continuous feature frame counts."""
    n_packets = (n_samples + samples_per_packet - 1) // samples_per_packet
    expected_frames = settings.expected_frame_count(n_samples, win=win, hop=hop)
    return {
        "samples": int(n_samples),
        "packets": int(n_packets),
        "expected_features": int(expected_frames),
    }


def extract_loss_record(
    tag: str,
    port_name: str,
    speed: float,
    res: dict[str, Any],
    predicted_packets: int,
    skip: tuple[int, ...] = (),
) -> dict[str, Any]:
    """Flatten board_link.stream() output into a single Mission 4 accounting row."""
    board = res.get("board") or {}
    received_features = int(res["features"].shape[0])
    packets_sent = int(res["packets_sent"])
    frames_ok = int(board.get("frames_ok", -1))
    seq_gaps = int(board.get("seq_gaps", -1))
    bad_crc = int(board.get("bad_crc", -1))
    dup = int(board.get("dup", -1))
    samples_rx = int(board.get("samples", -1))
    bad_crc_back = int(res.get("bad_crc_back", -1))
    expected_features = int(res.get("expected_features", 0))
    lost_features = int(res.get("lost_features", expected_features - received_features))
    uart_errors = int(board.get("uart_errors", 0))

    zero_loss = (
        len(skip) == 0
        and packets_sent == predicted_packets
        and frames_ok == packets_sent + 1   # the board also counts the END frame in frames_ok
        and seq_gaps == 0
        and bad_crc == 0
        and bad_crc_back == 0
        and dup == 0
        and lost_features == 0
        and uart_errors == 0
    )

    return {
        "tag": tag,
        "port": port_name,
        "speed": speed,
        "skip": ",".join(str(s) for s in skip) if skip else "none",
        "packets_sent": packets_sent,
        "frames_ok": frames_ok,
        "seq_gaps": seq_gaps,
        "bad_crc": bad_crc,
        "bad_crc_back": bad_crc_back,
        "dup": dup,
        "uart_errors": uart_errors,
        "samples_rx": samples_rx,
        "expected_features": expected_features,
        "received_features": received_features,
        "lost_features": lost_features,
        "avg_us": int(board.get("avg_us", 0)),
        "max_us": int(board.get("max_us", 0)),
        "zero_loss": zero_loss,
    }


def measure_first_sample_shift(
    clean_first: np.ndarray,
    skip_first: np.ndarray,
    packet_idx_after: int = 201,
    samples_per_packet: int = settings.SAMPLES_PER_PACKET,
    win: int = settings.WIN,
    hop: int = settings.HOP,
) -> dict[str, int]:
    """Compare clean vs skip=(10, 11, 200) first_sample values after the final gap.

    Returns both the raw sample shift at the boundary frame and whether the
    board compensated for the skipped packets' sample offset.
    """
    sample_threshold = packet_idx_after * samples_per_packet
    clean_idx = int(np.searchsorted(clean_first, sample_threshold))
    clean_tail = clean_first[clean_idx:]
    skip_tail = skip_first[clean_idx - len(DEFAULT_SKIP) :] if len(skip_first) >= clean_idx else np.array([], dtype=np.int64)

    n_cmp = min(len(clean_tail), len(skip_tail))
    if n_cmp == 0:
        return {"post_gap_shift_samples": -1, "tail_aligned": 0}

    # If the board fixed the shift, skip_first will contain every clean_tail
    # sample index at the same timeline position; if unfixed, it lags by 960.
    aligned_matches = int(np.isin(clean_tail, skip_first).all())
    unfixed_diff = 0 if aligned_matches else int(np.median(clean_tail[:n_cmp] - skip_tail[:n_cmp]))
    return {
        "post_gap_shift_samples": unfixed_diff,
        "expected_shift_if_unfixed": len(DEFAULT_SKIP) * samples_per_packet,
        "tail_aligned": aligned_matches,
        "hop": hop,
        "win": win,
    }


def run_loss_accounting(board: Any, port_name: str, save_npz_path: str | None = None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Run the 144-clip baseline, skip=(10,11,200) test, and optionally save dataset."""
    payload, n_samples = build_team_payload()
    pred = predict_stream_counts(n_samples=n_samples)
    print(f"[Prediction] 144 clips: samples={pred['samples']:,}, packets={pred['packets']:,}, frames={pred['expected_features']:,}")

    rows: list[dict[str, Any]] = []

    # 1. Baseline 144-clip run at speed=1.0
    clean_res = board.stream(
        payload,
        fs=settings.FS,
        fmt=settings.FMT,
        scale=settings.SCALE,
        win=settings.WIN,
        hop=settings.HOP,
        nfft=settings.NFFT,
        mels=settings.MELS,
        mfcc=settings.MFCC,
        feat=True,
        store=settings.STORE,
        speed=settings.SPEED,
        samples_per_packet=settings.SAMPLES_PER_PACKET,
    )
    clean_row = extract_loss_record("baseline_144", port_name, settings.SPEED, clean_res, pred["packets"])
    rows.append(clean_row)
    print(
        f"[Baseline] packets_sent={clean_row['packets_sent']} frames_ok={clean_row['frames_ok']} "
        f"seq_gaps={clean_row['seq_gaps']} bad_crc={clean_row['bad_crc']} "
        f"lost_features={clean_row['lost_features']} zero_loss={clean_row['zero_loss']}"
    )

    # 2. Label frames and optionally export team05_dataset.npz
    labelled = m4_label.label_frames(clean_res["features"], clean_res["first_sample"])
    print(
        f"[Label] raw={labelled['raw_frames']} kept={labelled['kept_frames']} "
        f"straddling_dropped={labelled['straddling_dropped']} counts={labelled['class_counts']}"
    )
    if save_npz_path is not None:
        m4_label.save_dataset(save_npz_path, labelled)
        print(f"[Saved] {save_npz_path}")

    # 3. Skip=(10, 11, 200) test
    skip_res = board.stream(
        payload,
        fs=settings.FS,
        fmt=settings.FMT,
        scale=settings.SCALE,
        win=settings.WIN,
        hop=settings.HOP,
        nfft=settings.NFFT,
        mels=settings.MELS,
        mfcc=settings.MFCC,
        feat=True,
        store="none",
        speed=settings.SPEED,
        samples_per_packet=settings.SAMPLES_PER_PACKET,
        skip=DEFAULT_SKIP,
    )
    skip_row = extract_loss_record("skip_10_11_200", port_name, settings.SPEED, skip_res, pred["packets"], skip=DEFAULT_SKIP)
    shift_info = measure_first_sample_shift(clean_res["first_sample"], skip_res["first_sample"])
    skip_row["post_gap_shift_samples"] = shift_info["post_gap_shift_samples"]
    skip_row["tail_aligned"] = shift_info["tail_aligned"]
    rows.append(skip_row)
    print(
        f"[Skip {DEFAULT_SKIP}] seq_gaps={skip_row['seq_gaps']} bad_crc={skip_row['bad_crc']} "
        f"lost_features={skip_row['lost_features']} shift={shift_info['post_gap_shift_samples']} samples "
        f"(aligned={bool(shift_info['tail_aligned'])})"
    )
    return rows, labelled


def run_speed_sweep(
    board: Any,
    port_name: str,
    speeds: list[float],
    sweep_clips: int = 24,
) -> list[dict[str, Any]]:
    """Sweep streaming speed upward on a port until data goes missing or fails."""
    payload, n_samples = build_team_payload(max_clips=sweep_clips)
    pred = predict_stream_counts(n_samples=n_samples)
    rows: list[dict[str, Any]] = []
    fastest_zero = 0.0

    for spd in speeds:
        res = board.stream(
            payload,
            fs=settings.FS,
            fmt=settings.FMT,
            scale=settings.SCALE,
            win=settings.WIN,
            hop=settings.HOP,
            nfft=settings.NFFT,
            mels=settings.MELS,
            mfcc=settings.MFCC,
            feat=True,
            store="none",
            speed=spd,
            samples_per_packet=settings.SAMPLES_PER_PACKET,
        )
        row = extract_loss_record(f"sweep_{sweep_clips}clips", port_name, spd, res, pred["packets"])
        rows.append(row)
        if row["zero_loss"] and (spd == 0.0 or spd > fastest_zero):
            fastest_zero = spd
        print(
            f"[Sweep {port_name} speed={spd}] zero_loss={row['zero_loss']} "
            f"seq_gaps={row['seq_gaps']} bad_crc={row['bad_crc']} lost={row['lost_features']}"
        )
        if not row["zero_loss"]:
            break

    print(f"[Sweep summary {port_name}] fastest zero-loss speed tested = {fastest_zero}")
    return rows


def run_sim() -> None:
    """Execute Mission 4 offline end-to-end against tools.sim_board.SimBoard."""
    from tools.sim_board import SimBoard

    board = SimBoard(port="SIM_USB", variant="fast")
    try:
        rows, _ = run_loss_accounting(board, "SIM_USB", save_npz_path=None)
    finally:
        board.close()

    out_csv = os.path.join(_RESULTS_DIR, f"m4_sim_{_timestamp()}.csv")
    _write_csv(out_csv, rows)
    print(f"[CSV] Wrote simulation report -> {out_csv}")


def run_board(port: str, com_port: str | None, baud: int, out_dataset: str) -> None:
    """Execute Mission 4 live hardware run on ESP32-S3."""
    from board_link import Board

    all_rows: list[dict[str, Any]] = []
    usb = Board(port, baud=baud)
    try:
        if not usb.ping():
            raise RuntimeError(f"Board on {port} did not answer PING")
        rows, _ = run_loss_accounting(usb, "USB", save_npz_path=out_dataset)
        all_rows.extend(rows)
        all_rows.extend(run_speed_sweep(usb, "USB", USB_SPEED_SWEEP))
    finally:
        usb.close()

    if com_port:
        com = Board(com_port, baud=baud)
        try:
            if not com.ping():
                raise RuntimeError(f"Board on {com_port} did not answer PING")
            all_rows.extend(run_speed_sweep(com, f"COM_{baud}", COM_SPEED_SWEEP))
        finally:
            com.close()

    out_csv = os.path.join(_RESULTS_DIR, f"m4_board_{_timestamp()}.csv")
    _write_csv(out_csv, all_rows)
    print(f"[CSV] Wrote board measurements -> {out_csv}")


def _main() -> None:
    ap = argparse.ArgumentParser(description="Team 5 Mission 4 loss accounting & labelling runner.")
    sub = ap.add_subparsers(dest="mode", required=True)
    sub.add_parser("sim", help="Run Mission 4 checks offline against tools.sim_board.SimBoard")
    b = sub.add_parser("board", help="Run Mission 4 live on the ESP32-S3")
    b.add_argument("--port", default=settings.USB_PORT, required=settings.USB_PORT is None, help="Native USB port")
    b.add_argument("--com-port", default=settings.COM_PORT, help="Optional COM/UART bridge port for speed sweep")
    b.add_argument("--baud", type=int, default=settings.BAUD, help="UART baud rate (default from settings.py)")
    b.add_argument("--out", default=os.path.join(_REPO_ROOT, "data", "team05_dataset.npz"), help="Output .npz dataset path")

    args = ap.parse_args()
    if args.mode == "sim":
        run_sim()
    else:
        run_board(args.port, args.com_port, args.baud, args.out)


if __name__ == "__main__":
    _main()
