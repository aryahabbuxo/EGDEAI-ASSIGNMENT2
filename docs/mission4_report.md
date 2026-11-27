# Mission 4 Record: Nothing Lost

**Team 5 (Edgy)** | AI255TBD Edge AI, Module 2 ("The Doorbell's Ears")  
**Role Rotation (Mission 4):** Builder: **Anushka Phookan** | Measurer: Arya | Skeptic: Bhavanish | Scribe: Kanishk

> **Status:** Aim, Background, Predictions, and test plan are ready. Board measurements, `skip=(10, 11, 200)` verification, zero-loss speed sweep, and `team05_dataset.npz` generation will be populated during Saturday evening's board slot (`m4_loss.py` & `label.py`).

---

## 1. Aim

Prove that all **144 Team 5 audio clips** stream cleanly from laptop to ESP32-S3 at real time (`speed=1`) with **zero lost or corrupted packets**, verify that our loss-accounting checks catch intentional packet drops (`skip=(10, 11, 200)`), fix the board's sample-counter shift so a lost packet cannot mislabel all subsequent frames, find the fastest zero-loss `speed` on both `USB` and `COM`, build the labelled dataset (`team05_dataset.npz`), and document it in a half-page data card (`data_card.md`).

---

## 2. Background

- **Stream & packet framing (`settings.py`, `board_link.py`, `doorbell_board_starter.ino`):**
  - Team 5 has `144` clips (`24` each of `on`, `off`, `stop`, `go`, `_unknown`, `_silence`), each `1.0 s` at `fs = 16,000 Hz` (`16,000` samples/clip).
  - Format: `i16` (`2` bytes/sample), `scale = 1.0`, `antialias = True`, `store = "psram"`.
  - Packet size: `samples_per_packet = 320` (`20 ms` audio chunks, `640` payload bytes + `13` framing/CRC bytes = `653` wire bytes/packet).
  - Feature framing: `win = 480` (`30 ms`), `hop = 320` (`20 ms`), `nfft = 512`, `mels = 40`, `mfcc = 0`.
- **Two independent failure detectors:**
  - **Sequence number (`seq` u32):** detects *missing* or *duplicated* packets (`seq_gaps`, `dup` in `doorbell_board_starter.ino` lines 193–195).
  - **CRC32 (`zlib.crc32`):** detects *corrupted* packets (`bad_crc` on the board, `bad_crc_back` on the laptop).
- **Why `first_sample` shifts in the starter sketch:**
  - In `doorbell_board_starter/doorbell_board_starter.ino`, `st.samples` is incremented only by the samples in packets that *arrive*. When a packet is dropped, `st.seqGaps` increments (`seq - st.lastSeq - 1`), but `st.samples` does not advance by the missing packet's samples. Every later feature frame's `first_sample` is therefore shifted backward, misaligning `first_sample` against `clip_list()`.

---

## 3. Prediction

Written from `settings.py` and the README's formulas before measuring on the board:

1. **Full 144-clip continuous stream (`fs = 16,000 Hz`, `samples_per_packet = 320`, `win = 480`, `hop = 320`):**
   - **Total samples:** `144 * 16,000 = 2,304,000` samples (`4,608,000` payload bytes = `4.39 MiB`).
   - **Total packets (`packets_sent`):** `2,304,000 / 320 = 7,200` packets (`frames_ok = 7,200` at zero loss).
   - **Expected feature frames (`expected_features`):** `((2,304,000 - 480) // 320) + 1 = 7,199` frames (`49` whole frames per clip if isolated, or `7,199` across the continuous 144 s stream including `143` boundary-straddling frames).
   - **Zero-loss `speed=1` run:** `seq_gaps = 0`, `bad_crc = 0`, `bad_crc_back = 0`, `dup = 0`, `samples = 2,304,000`, `lost_features = 0`.
2. **Intentional drop test (`skip=(10, 11, 200)`):**
   - Exactly `3` packets are withheld by the laptop (`packets_sent = 7,197` on the full 144-clip stream, or `N - 3` on an `N`-packet test), producing `seq_gaps = 3` (`2` at packet `12` + `1` at packet `201`), `bad_crc = 0`, `3 * 320 = 960` missing samples, and `lost_features = 3` (`7,196` received vs `7,199` expected).
   - **Before the label-shift fix:** `first_sample` shifts back by `960` samples (`3` packets × `320` samples) after packet `200`, causing every subsequent clip boundary to be mislabelled by `60 ms` (`3` frames).
   - **After the label-shift fix:** when `seq` jumps by `gap = seq - st.lastSeq - 1`, advancing `st.samples` by `gap * (len / fmtBytes)` (and resetting `fcount = 0` so no window mixes pre-gap and post-gap samples) keeps all subsequent `first_sample` values aligned to their true timeline position.
3. **Zero-loss speed limit (`USB` vs `COM` at `921,600` baud):**
   - On `COM` (`921,600` baud = `92,160 B/s` max), `16 kHz i16` requires `32,650 B/s` (`~2.82x` max theoretical link speed, so `seq_gaps > 0` should appear around `speed = 3–4` when the receive buffer overflows).
   - On native `USB`, the link runs at USB speed, so zero-loss `speed` will be limited by board processing / USB CDC flow control rather than baud rate.
4. **Straddling-frame policy:**
   - Frames whose `[first_sample, first_sample + 480)` window crosses a `16,000`-sample clip boundary (`143` frames total in a clean continuous 144-clip stream) mix two classes and will be **dropped** so every frame in `team05_dataset.npz` has a pure single-clip label (`7,199 - 143 = 7,056` clean frames = `49` frames/clip × `144` clips = `1,176` frames/class).

---

## 4. Method

1. **Loss-accounting script (`m4_loss.py`):**
   - Streams all 144 Team 5 clips using `settings.py` (`fs=16000`, `fmt="i16"`, `scale=1.0`, `antialias=True`, `win=480`, `hop=320`, `nfft=512`, `mels=40`, `mfcc=0`, `store="psram"`).
   - Logs `packets_sent`, `board["frames_ok"]`, `board["seq_gaps"]`, `board["bad_crc"]`, `board["dup"]`, `board["samples"]`, `expected_features`, `len(features)`, `lost_features`, and `bad_crc_back`.
2. **Controlled drop test (`skip=(10, 11, 200)`):**
   - Runs with `skip=(10, 11, 200)` before and after the sketch label-shift fix (agreed with Kanishk, who owns `doorbell_board_starter.ino`) and verifies `first_sample` alignment.
3. **Fastest zero-loss speed sweep:**
   - Sweeps `speed` upward on `COM` (and `USB`) until `seq_gaps > 0` or `lost_features > 0`, recording the fastest zero-loss `speed` for each port in `results/`.
4. **Labelling & dataset export (`label.py`):**
   - Maps each frame's `first_sample` to `clip_list(5)`, drops straddling frames where `first_sample // 16000 != (first_sample + win - 1) // 16000`, and saves `features`, `label`, `clip_id`, and `first_sample` to `team05_dataset.npz`.

---

## 5. Observations

### A. 144-Clip Baseline Run (`speed=1.0`, `USB` port)
`[PENDING BOARD RUN — Sat evening]`

| Metric | Predicted | Measured | Match? |
|---|---:|---:|---|
| `packets_sent` | 7,200 | `[FILL]` | `[FILL]` |
| `board["frames_ok"]` | 7,200 | `[FILL]` | `[FILL]` |
| `board["seq_gaps"]` | 0 | `[FILL]` | `[FILL]` |
| `board["bad_crc"]` | 0 | `[FILL]` | `[FILL]` |
| `bad_crc_back` | 0 | `[FILL]` | `[FILL]` |
| `board["samples"]` | 2,304,000 | `[FILL]` | `[FILL]` |
| `expected_features` / received | 7,199 / 7,199 | `[FILL]` | `[FILL]` |
| `lost_features` | 0 | `[FILL]` | `[FILL]` |

### B. Intentional Drop Test (`skip=(10, 11, 200)`)
`[PENDING BOARD RUN — Sat evening]`

- **Before label-shift fix:** `seq_gaps = [FILL]`, `first_sample` shift after packet 200 = `[FILL]` samples.
- **After label-shift fix:** `seq_gaps = [FILL]`, `first_sample` alignment = `[FILL]`.

### C. Fastest Zero-Loss Speed Sweep (`USB` vs `COM`)
`[PENDING BOARD RUN — Sat evening]`

| Port | Baud | Fastest zero-loss `speed` | First failing `speed` | Failure mode (`seq_gaps` / `bad_crc` / `lost_features`) |
|---|---:|---:|---:|---|
| `USB` | N/A (USB CDC) | `[FILL]` | `[FILL]` | `[FILL]` |
| `COM` | 921,600 | `[FILL]` | `[FILL]` | `[FILL]` |

### D. Dataset Summary (`team05_dataset.npz`)
`[PENDING BOARD RUN — Sat evening]`

- Total received frames: `[FILL]`
- Straddling frames dropped: `[FILL]`
- Saved frames: `[FILL]` (`[FILL]` per class across 6 classes)

---

## 6. Analysis

`[FILL AFTER SATURDAY EVENING BOARD RUN]`
- Compare predicted vs. measured counts and explain any gap.
- Explain why `seq` and `CRC32` catch different failure modes (missing/reordered packets vs. bit-level corruption) and what happens when the board's receive buffer overflows at high `speed` on `COM`.
- Explain the label-shift fix in `doorbell_board_starter.ino` and the straddling-frame decision.
- Log everything that broke during setup/streaming (ports, buffer overflows, Tools/sketch issues) and how we fixed it.

---

## 7. What We Learnt

`[FILL AFTER SATURDAY EVENING BOARD RUN]`

---

## 8. LLM Log

| Date | Prompt / Question | Summary of LLM Answer | How We Verified / Used It |
|---|---|---|---|
| 2026-11-27 | `[Add any Mission 4 LLM prompts used]` | `[Summary]` | `[Verified against board_link.py / board run]` |
