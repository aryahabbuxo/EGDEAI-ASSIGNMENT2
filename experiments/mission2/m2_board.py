"""
m2_board.py -- Mission 2 board steps. Run by whoever has the board plugged in.

    python -m experiments.mission2.m2_board --port COM12 info          # 1. memory numbers (fs_total, psram)
    python -m experiments.mission2.m2_board --port COM12 capacity      # 2. longest recording in SRAM, then PSRAM
    python -m experiments.mission2.m2_board --port COM12 full          # 3. stream all 144 clips (team settings), SAVE
    python -m experiments.mission2.m2_board --port COM12 verify        # 4. AFTER unplug+replug: dump flash, check CRC

Settings come from settings.py. Needs the sketch's cmdSave() finished for `full` / `verify`.
Results are appended to results/mission2/m2_board.csv.
"""
from __future__ import annotations
import argparse, csv, os, time, zlib
import numpy as np
import settings as cfg
from board_link import Board
from quantise import pack
from team_audio import clip_list, get_clip

_RESULTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "results", "mission2")
os.makedirs(_RESULTS_DIR, exist_ok=True)
LOG = os.path.join(_RESULTS_DIR, "m2_board.csv")


def log(step, **kw):
    new = not os.path.exists(LOG)
    with open(LOG, "a", newline="") as fh:
        w = csv.writer(fh)
        if new: w.writerow(["time", "step", "detail"])
        w.writerow([time.strftime("%Y-%m-%d %H:%M:%S"), step, kw])
    print(step, kw)


def payload_all(fs, fmt, scale, aa):
    parts = [pack(get_clip(cfg.TEAM, i, fs=fs, antialias=aa), fmt, scale) for i, _ in clip_list(cfg.TEAM)]
    return b"".join(parts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True)
    ap.add_argument("--baud", type=int, default=cfg.BAUD)
    ap.add_argument("step", choices=["info", "capacity", "full", "verify"])
    a = ap.parse_args()
    b = Board(a.port, a.baud)
    try:
        if a.step == "info":
            log("info", **b.info())

        elif a.step == "capacity":
            # Stream 1 s clips of the team's chosen format until the store fills (store_full > 0).
            one = pack(get_clip(cfg.TEAM, 0, fs=cfg.FS, antialias=cfg.ANTIALIAS), cfg.FMT, cfg.SCALE)
            for where, want in (("sram", 300_000), ("sram", 150_000), ("psram", 8_000_000)):
                n = max(1, want // len(one))
                try:
                    r = b.stream(one * n, fs=cfg.FS, fmt=cfg.FMT, scale=cfg.SCALE, win=cfg.WIN, hop=cfg.HOP,
                                 nfft=cfg.NFFT, mels=cfg.MELS, mfcc=cfg.MFCC, feat=False, store=where,
                                 max_bytes=want, speed=0)
                    log("capacity", where=where, asked=want, board=r["board"])
                except Exception as e:  # ERR alloc / ERR no psram: copy the message into the report!
                    log("capacity_error", where=where, asked=want, error=str(e))

        elif a.step == "full":
            data = payload_all(cfg.FS, cfg.FMT, cfg.SCALE, cfg.ANTIALIAS)
            log("payload", bytes=len(data), crc32=f"{zlib.crc32(data):08x}")
            r = b.stream(data, fs=cfg.FS, fmt=cfg.FMT, scale=cfg.SCALE, win=cfg.WIN, hop=cfg.HOP, nfft=cfg.NFFT,
                         mels=cfg.MELS, mfcc=cfg.MFCC, feat=False, store=cfg.STORE, max_bytes=len(data) + 1024,
                         speed=cfg.SPEED)
            log("stream", board=r["board"])
            log("save", **b.save())
            log("info_after", **b.info())

        elif a.step == "verify":
            data = payload_all(cfg.FS, cfg.FMT, cfg.SCALE, cfg.ANTIALIAS)
            sent = zlib.crc32(data)
            got = b.dump("flash")
            log("verify", sent_crc=f"{sent:08x}", flash_crc=f"{zlib.crc32(got):08x}", sent_bytes=len(data),
                flash_bytes=len(got), match=(got == data))
    finally:
        b.close()


if __name__ == "__main__":
    main()
