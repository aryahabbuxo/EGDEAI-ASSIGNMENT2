# Mission 4 Record: Nothing Lost

**Team 5 (Edgy)** | AI255TBD Edge AI, Module 2 ("The Doorbell's Ears")  
**Role Rotation (Mission 4):** Builder: **Anushka Phookan** | Measurer: Arya | Skeptic: Bhavanish | Scribe: Kanishk

> **Status:** Board runs done on 28 Nov 2026 (ESP32-S3 on the native USB port `/dev/cu.usbmodem101` and the COM port `/dev/cu.usbmodem5CE52175601`, macOS). Raw numbers: `results/mission4/m4_board_20261128_221459.csv`, `results/mission4/m4_effective_speed_20261128_2220.csv`, `results/mission4/m4_audit_board_20261128_2305.csv`.

---

## 1. Aim

Prove that all **144 Team 5 audio clips** stream cleanly from laptop to ESP32-S3 at real time (`speed=1`) with **zero lost or corrupted packets**, verify that our loss-accounting checks catch intentional packet drops (`skip=(10, 11, 200)`), fix the board's sample-counter shift so a lost packet cannot mislabel all subsequent frames, find the fastest zero-loss `speed` on both `USB` and `COM`, build the labelled dataset (`data/team05_dataset.npz`), and document it in a half-page data card (`data_card.md`).

---

## 2. Background

- **Stream & packet framing (`settings.py`, `board_link.py`, `doorbell_board_starter.ino`):**
  - Team 5 has `144` clips (`24` each of `on`, `off`, `stop`, `go`, `_unknown`, `_silence`), each `1.0 s` at `fs = 16,000 Hz` (`16,000` samples/clip).
  - Format: `i16` (`2` bytes/sample), `scale = 1.0`, `antialias = True`, `store = "psram"`.
  - Packet size: `samples_per_packet = 320` (`20 ms` audio chunks, `640` payload bytes + `13` framing/CRC bytes = `653` wire bytes/packet).
  - Feature framing: `win = 480` (`30 ms`), `hop = 320` (`20 ms`), `nfft = 512`, `mels = 40`, `mfcc = 0`.
- **Two independent failure detectors:**
  - **Sequence number (`seq` u32):** detects *missing* or *duplicated* packets (`seq_gaps`, `dup` in the receive loop of `runStream()` in `doorbell_board_starter.ino`).
  - **CRC32 (`zlib.crc32`):** detects *corrupted* packets (`bad_crc` on the board, `bad_crc_back` on the laptop).
- **Why `first_sample` shifts in the starter sketch:**
  - In `firmware/doorbell_board_starter/doorbell_board_starter.ino`, `st.samples` is incremented only by the samples in packets that *arrive*. When a packet is dropped, `st.seqGaps` increments (`seq - st.lastSeq - 1`), but `st.samples` does not advance by the missing packet's samples. Every later feature frame's `first_sample` is therefore shifted backward, misaligning `first_sample` against `clip_list()`.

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
   - Frames whose `[first_sample, first_sample + 480)` window crosses a `16,000`-sample clip boundary (`143` frames total in a clean continuous 144-clip stream) mix two classes and will be **dropped** so every frame in `data/team05_dataset.npz` has a pure single-clip label (`7,199 - 143 = 7,056` clean frames = `49` frames/clip × `144` clips = `1,176` frames/class).

---

## 4. Method

1. **Loss-accounting script (`experiments/mission4/m4_loss.py`):**
   - Streams all 144 Team 5 clips using `settings.py` (`fs=16000`, `fmt="i16"`, `scale=1.0`, `antialias=True`, `win=480`, `hop=320`, `nfft=512`, `mels=40`, `mfcc=0`, `store="psram"`).
   - Logs `packets_sent`, `board["frames_ok"]`, `board["seq_gaps"]`, `board["bad_crc"]`, `board["dup"]`, `board["samples"]`, `expected_features`, `len(features)`, `lost_features`, and `bad_crc_back`.
2. **Controlled drop test (`skip=(10, 11, 200)`):**
   - Runs with `skip=(10, 11, 200)` before and after the sketch label-shift fix (agreed with Kanishk, who owns `firmware/doorbell_board_starter/doorbell_board_starter.ino`) and verifies `first_sample` alignment.
3. **Fastest zero-loss speed sweep:**
   - Sweeps `speed` upward on `COM` (and `USB`) until `seq_gaps > 0` or `lost_features > 0`, recording the fastest zero-loss `speed` for each port in `results/mission4/`.
4. **Labelling & dataset export (`label.py`):**
   - Maps each frame's `first_sample` to `clip_list(5)`, drops straddling frames where `first_sample // 16000 != (first_sample + win - 1) // 16000`, and saves `features`, `label`, `clip_id`, and `first_sample` to `data/team05_dataset.npz`.

---

## 5. Observations

All runs: `fs = 16,000`, `i16`, `scale = 1.0`, `antialias = True`, `win = 480`, `hop = 320`, `nfft = 512`, `mels = 40`, `samples_per_packet = 320`, sketch with the label-shift fix (commit `d1f247a`) and Arya's fast `features.h`. Arduino Tools: ESP32S3 Dev Module, USB CDC On Boot Enabled, PSRAM OPI PSRAM, Flash Size 16MB, partition table from `firmware/doorbell_board_starter/partitions.csv` (`fs_total = 9,830,400` bytes).

### A. 144-Clip Baseline Run (`speed=1.0`, `USB` port, `store="psram"`)

| Metric | Predicted | Measured | Match? |
|---|---:|---:|---|
| `packets_sent` | 7,200 | 7,200 | Yes |
| `board["frames_ok"]` | 7,200 | 7,201 | Gap explained in §6 (the END frame is counted) |
| `board["seq_gaps"]` | 0 | 0 | Yes |
| `board["bad_crc"]` | 0 | 0 | Yes |
| `board["dup"]` | 0 | 0 | Yes |
| `bad_crc_back` | 0 | 0 | Yes |
| `board["uart_errors"]` | 0 | 0 | Yes |
| `board["samples"]` | 2,304,000 | 2,304,000 | Yes |
| `expected_features` / received | 7,199 / 7,199 | 7,199 / 7,199 | Yes |
| `lost_features` | 0 | 0 | Yes |
| `compute_us` avg / max | — | 570 / 616 us | 35x inside the 20,000 us budget |

### B. Intentional Drop Test (`skip=(10, 11, 200)`, `USB`, `speed=1.0`)

| Metric | Predicted (fix) | Measured on board (fix) |
|---|---:|---:|
| `packets_sent` | 7,197 | 7,197 |
| `seq_gaps` | 3 | 3 |
| `bad_crc` | 0 | 0 |
| `board["samples"]` | 2,303,040 | 2,303,040 |
| received / expected features | 7,196 / 7,199 | 7,194 / 7,199 |
| `lost_features` | 3 | 5 |
| `first_sample` shift after packet 200 | 0 | 0 (`tail_aligned = 1`) |

- **Before the fix (starter receive loop):** every frame after the gap starts 960 samples (3 × 320, 60 ms) earlier than it should. Shown with `tools/sim_board.py` (`results/mission4/m4_sim_20261128_224500.csv`: `shift = 960`) and by compiling the original sketch's own code on the laptop and feeding it the exact bytes `board_link.py` sends (`shift = 960`). Not re-run on the board.
- **After the fix, on the board:** in the full run every clean-run frame after packet 201 is also in the skip run at the same `first_sample` (`tail_aligned = 1`). A repeat with 24 clips (`results/mission4/m4_audit_board_20261128_2305.csv`) also compared the features: all 1,194 returned frames sit on the clean run's `k × 320` grid, their features are bit-identical to the clean run's frames with the same `first_sample`, and they are exactly the frames whose window avoids the missing packets.

### C. Fastest Zero-Loss Speed (24 clips, `feat=True`, `store="none"`)

`speed` is what the laptop asks for; "effective" is audio length ÷ the board's own receive time (`board["ms"]`).

| Port | Requested `speed` | Effective speed | `seq_gaps` | `bad_crc` | `lost_features` | Zero loss? |
|---|---:|---:|---:|---:|---:|---|
| `USB` | 4 | 4.00x | 0 | 0 | 0 | Yes |
| `USB` | 5 (×2 runs) | 5.00x | 0 | 0 | 0 | Yes |
| `USB` | 6 | 5.85x | 286 | 143 | 321 | **No** |
| `USB` | 8 | 7.79x | 1,064 | 539 | 1,083 | No |
| `COM` 921,600 | 2 | 2.00x | 0 | 0 | 0 | Yes |
| `COM` 921,600 | 4 | 2.82x | 0 | 0 | 0 | Yes |
| `COM` 921,600 | 8 | 2.82x | 0 | 0 | 0 | Yes |
| `COM` 921,600 | 0 (as fast as possible) | 2.82x | 0 | 0 | 0 | Yes |

- **Fastest zero-loss setting:** `USB` 5x real time with features on (6x with features off, see §6); `COM` at 921,600 baud 2.82x (about 90,300 B/s of audio). COM never lost data in our sweep: above 2.82x the link itself, not the board, sets the pace.
- `m4_loss.py`'s own sweep (`results/mission4/m4_board_20261128_221459.csv`) agrees: USB clean at 1, 2 and 4, failing at 8 (`seq_gaps = 1,016`, `bad_crc = 519`); COM clean at every setting including 0.

### D. Dataset Summary (`data/team05_dataset.npz`, from run A)

- Received frames: 7,199 (1,200 per class by the clip each frame starts in; `_silence` 1,199 because the last clip has no following clip to straddle).
- Straddling frames dropped: 143 (exactly one per clip boundary).
- Saved frames: **7,056** = 49 per clip × 144 clips = **1,176 per class** across 6 classes.
- Stored per frame: `features` (40 log-mel, float32), `label`, `label_id`, `clip_id`, `first_sample`; plus `classes`, `team` and the stream settings.
- Checks on the saved file: every frame lies inside one clip and its `clip_id` and label match `clip_list(5)`; every `first_sample` is a multiple of 320; no NaN or infinite values; board features are within **0.000061 dB** (mean 0.0000018 dB) of `features_np.py` run on the same quantised samples (limit 0.05 dB).

---

## 6. Analysis

**Predicted against measured.** Every count matched except two, and both have an explanation we checked.

1. `frames_ok = 7,201`, not 7,200. The sketch increments `frames_ok` for every frame that passes the CRC and sequence checks, and that includes the END (`'E'`) frame, which has a sequence number too. So a clean stream gives `packets_sent + 1`. Our first board run reported `zero_loss = False` because `m4_loss.py` compared `frames_ok` to `packets_sent`; nothing was lost. We changed the check (and the simulator and test) to expect `packets_sent + 1`.
2. `lost_features = 5` in the skip test, not 3. The prediction assumed the fix would only correct `first_sample`. Our fix also throws away the half-filled window at a gap, because a frame built from audio on both sides of a gap would be wrong. The frames whose 30 ms window touches a missing packet are lost: packets 10–11 (samples 3,200–3,839) touch frames 9, 10 and 11; packet 200 (samples 64,000–64,319) touches frames 199 and 200. That is 5 frames, the number we measured.

**Sequence numbers and CRC catch different failures.** A missing packet leaves a jump in `seq` (`seq_gaps`), but every packet that does arrive is intact (`bad_crc = 0`), as in the skip test. A damaged packet arrives but fails its CRC (`bad_crc`). At USB 6x and 8x we saw both together (for example `seq_gaps = 286`, `bad_crc = 143` at 6x). Our explanation, which we have not tested directly: when the board falls behind, its receive buffer fills and bytes are dropped, so some packets arrive cut short (bad CRC) and others never arrive at all (sequence gap).

**USB and COM are limited by different things.** COM at 921,600 baud carries 92,160 B/s (10 bits per byte). One 320-sample packet is 653 bytes on the wire, so real time needs 32,650 B/s and the most the wire allows is 92,160 ÷ 32,650 = **2.82x**, exactly what we measured. Above that the laptop simply waits for the wire, so data is never lost; it just cannot go faster. USB has no baud limit (the "baud" is ignored), so the laptop can send faster than the board keeps up. With features on, the board starts losing data between 5x and 6x. The feature work matters: with `feat=False` the same 24 clips streamed with zero loss at 6x (twice) and lost data at 8x (twice), while with `feat=True` 6x lost data again (`results/mission4/m4_audit_board_20261128_2305.csv`). Computing and sending back features therefore lowers the USB limit from between 6x and 8x to between 5x and 6x. At 6x the average compute time also rose from 570 us to 793 us per frame.

**The label-shift fix.** The starter only added received samples to `st.samples`, so after a gap every later `first_sample` was early by the missing samples (960 for our skip test), and `label.py` would label every later frame near a clip boundary with the previous clip. The fix (in `runStream()` and `pushSamples()`):
- when `seq` jumps, adds `missing × samples-per-packet` to a gap counter that `first_sample` includes;
- drops the window being filled, so no frame mixes audio from both sides of a gap;
- skips samples until the next multiple of `hop`, so frames restart exactly where a loss-free stream would put them.
It also counts a lost *first* packet, which the starter missed (`st.lastSeq >= 0` excluded it). Samples per packet are taken from the first `'D'` packet received.

**Straddling frames.** 143 frames have a 30 ms window that crosses a 1 s clip boundary. They mix two clips (and often two classes), so we drop them instead of guessing a label. This keeps 49 frames per clip, the same count as streaming each clip on its own.

**What broke and how we fixed it.**
- `zero_loss` was mis-reported because of the END frame (above).
- On macOS the board's two ports appear as `/dev/cu.usbmodem101` (native USB: macOS lists it as Espressif "USB JTAG_serial debug unit", vendor ID 0x303A) and `/dev/cu.usbmodem5CE52175601` (COM: macOS lists it as "USB Single Serial", vendor ID 0x1A86, the WCH USB-to-UART bridge). Arduino IDE labelled the native port "Ozobot DRVKit" from its USB ID; we confirmed the real device in the macOS USB device list.
- The COM sweep's "fastest zero-loss speed = 0" looked like unlimited speed; timing the board showed the link caps it at 2.82x.

---

## 7. What We Learnt

- A zero-loss claim needs both checks: sequence numbers for missing packets and CRC for damaged ones. We saw each alone (skip test) and both together (USB overflow).
- Loss accounting must know the protocol exactly: one END frame was enough to make a perfect run look lossy.
- Fixing labels after a loss is not just arithmetic on `first_sample`. The frames that cover the missing audio have to go, so a loss of 3 packets costs 5 frames.
- "No loss at speed 0" does not mean "infinitely fast". On COM the wire sets the speed (2.82x at 921,600 baud); on USB the board's own load does (5x with features on; 6x clean and 8x lossy with features off).
- At `speed = 1` both ports have room: COM 2.82x and USB 5x over real time.

---

## 8. LLM Log

| Date | Prompt / Question | Summary of LLM Answer | How We Verified / Used It |
|---|---|---|---|
| 2026-11-28 | Why does `first_sample` shift after a lost packet, and how should the sketch handle it? | The board counts only received samples, so every later frame starts early by the missing samples. Fix: add the missing packets' samples to the count, drop the half-filled window, restart frames on the next multiple of `hop`. Predicted 5 lost frames instead of 3 in the skip test. | Board run with `skip=(10, 11, 200)`: `seq_gaps = 3`, `first_sample` shift `0`, `lost_features = 5` (`results/mission4/m4_board_20261128_221459.csv`); 24-clip repeat: every returned frame bit-identical to the clean run's frame at the same `first_sample` (`results/mission4/m4_audit_board_20261128_2305.csv`). |
| 2026-11-28 | Why does a clean run report `frames_ok = 7,201` and `zero_loss = False`? | The sketch also counts the END frame in `frames_ok`, so a clean stream gives `packets_sent + 1`. | Confirmed in the sketch's receive loop; after correcting the check, the rerun reports `zero_loss = True` with `seq_gaps = 0`, `bad_crc = 0`, `lost_features = 0` (`results/mission4/m4_board_20261128_221459.csv`). |
| 2026-11-28 | Why does the COM sweep show zero loss even at `speed = 0`? | At 921,600 baud the wire carries 92,160 B/s; real time needs 32,650 B/s, so the link caps COM at about 2.82x and the laptop waits for it instead of losing data. | Measured 2.82x effective on COM at requested speeds 4, 8 and 0, all zero loss; USB with features on zero loss up to 5x, loss at 6x (`results/mission4/m4_effective_speed_20261128_2220.csv`). |
