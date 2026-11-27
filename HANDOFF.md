# Team 5 ("Edgy") — Module 2 Agent & Hardware Runbook

**Owner (Features & Compute / Mission 3):** Arya Habbu
**Team Number:** `5` (`team = 5` in `TEAMS.csv`)

This repository is set up end-to-end so that **all offline setup, NumPy verification, C++ optimization, numerical equivalence checks (`<= 0.05 dB`), plots, and protocol simulation work with zero hardware**, and **all ESP32-S3 hardware slots execute with single commands** once the board is connected.

---

## 1. Folder Structure

```text
team_05_module2/
├── settings.py                         # Shared Team 5 settings (imported by all scripts)
├── quantise.py                         # README-spec quantise/pack/unpack/SQNR
├── features_np.py                      # Arya's Mission 3 NumPy reference pipeline + class plot
├── m3_compute.py                       # Mission 3 CLI: `verify`, `sim`, and `board`
├── board_link.py                       # Faculty serial link client (ports/ping/info/stream/save/dump)
├── team_audio.py                       # Faculty audio generator (DO NOT EDIT)
├── speech_pool.npz                     # Faculty speech pool (DO NOT EDIT)
├── doorbell_board_starter/
│   ├── doorbell_board_starter.ino      # ESP32-S3 sketch (Kanishk owns cmdSave + label-shift fix)
│   └── features.h                      # Arya's optimized pure-C++ radix-2 FFT + sparse mel pipeline
├── reference/
│   ├── features_starter.h              # Untouched starter features.h (for before/after benchmarks)
│   └── doorbell_board_starter_orig.ino # Untouched starter sketch backup
├── tools/
│   ├── bench_features.cpp              # Laptop g++ harness for starter & fast features.h
│   └── sim_board.py                    # Protocol simulator backed by compiled C++ binaries
├── tests/
│   └── test_mission3.py                # Pytest suite (audio, quantise, NumPy, C++ <= 0.05 dB, sim)
├── docs/
│   ├── mission3_report.md              # 8-heading Mission 3 record (ready for board measurements)
│   ├── llm_log_mission3.md             # Pre-Mission 3 LLM question + optimization log
│   └── viva_and_memo_notes_arya.md     # Commitment memo bullets + Viva drill prep
├── plots/                              # Generated PNG plots
└── results/                            # Timestamped CSV measurement logs
```

---

## 2. Offline Verification (No Hardware Needed)

Run everything cleanly from `team_05_module2/`:

```powershell
# 1. Run automated pytest suite (audio, quantise, NumPy, C++ <= 0.05 dB, SimBoard)
python -m pytest -v

# 2. Run full Mission 3 verification across all 144 Team 5 clips + generate CSVs & plots
python m3_compute.py verify

# 3. Run protocol-accurate simulation (exercises Board.stream path without hardware)
python m3_compute.py sim
```

---

## 3. Arduino IDE Settings (ESP32-S3-DevKitC-1 N16R8)

Before flashing either `reference/features.h` (Friday slot) or `doorbell_board_starter/features.h` (Saturday slot):

- **Board:** `ESP32S3 Dev Module` (esp32 by Espressif Systems, v3.x)
- **USB CDC On Boot:** `Enabled`
- **PSRAM:** `OPI PSRAM` *(mandatory for N16R8; otherwise `ERR no psram`)*
- **Flash Size:** `16MB (128Mb)` *(mandatory for 4.4 MiB 144-clip recording)*
- **Partition Scheme:** Select a 16 MB scheme whose `spiffs` / LittleFS data partition has **>= 6 MB** (e.g. `16M Flash (3MB APP/9.9MB FATFS)` — verify `fs_total >= 5,000,000` via `python board_link.py --port <PORT> info` since `LittleFS.begin(true)` mounts the `spiffs`-labeled partition).

---

## 4. Hardware Board Slots (When ESP32-S3 Is Plugged In)

1. Discover both ports (native **USB** and **COM**/UART bridge):
   ```powershell
   python board_link.py ports
   python board_link.py --port <USB_PORT> info
   python board_link.py --port <COM_PORT> --baud 921600 info
   ```
2. **Friday Afternoon Slot (Starter `features.h` baseline):**
   - Temporarily copy `reference/features_starter.h` to `doorbell_board_starter/features.h` (backing up your fast copy first), flash the board, then restore your fast `doorbell_board_starter/features.h` right after.
   - Run:
     ```powershell
     python m3_compute.py board --port <USB_PORT> --com-port <COM_PORT> --phase starter
     ```
   - Note: `starter` takes ~50–100 ms/frame (~25–50 s for 10 s), so `stream()` may finish waiting before `'S'` arrives. `m3_compute.py` logs `"no summary: the board fell behind"` safely and waits for `PING` before starting the second port (press **RST** if needed).
3. **Saturday Midday Slot (Fast `features.h` verification + speed sweep):**
   - Flash the board with the optimized `doorbell_board_starter/features.h`.
   - Run:
     ```powershell
     python m3_compute.py board --port <USB_PORT> --phase fast
     ```
   - This automatically checks every returned feature vector against NumPy (`<= 0.05 dB` assertion), records `compute_us` & `lag_s`, sweeps `speed` (`1, 2, 4, 8, 16, 0`) for `feat=False` vs `feat=True`, and tests `25ms/10ms` (`hop=160`) and `13 MFCCs`.
4. Copy the numbers from `results/m3_board_*.csv` into Section 5B of `docs/mission3_report.md` and `docs/viva_and_memo_notes_arya.md`.
