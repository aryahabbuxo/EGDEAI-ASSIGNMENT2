# Team 5 ("Edgy") — Module 2 Agent & Hardware Runbook

**Owner (Features & Compute / Mission 3):** Arya Habbu
**Team Number:** `5` (`team = 5` in `TEAMS.csv`)

This repository is set up end-to-end so that **all offline setup, NumPy verification, C++ optimization, numerical equivalence checks (`<= 0.05 dB`), plots, and protocol simulation work with zero hardware**, and **all ESP32-S3 hardware slots execute with single commands** once the board is connected.

---

## 1. Folder Structure

```text
edge_ai_assignment2/
├── settings.py                                     # Shared Team 5 settings (imported by all scripts)
├── quantise.py                                     # README-spec quantise/pack/unpack/SQNR
├── features_np.py                                  # Arya's Mission 3 NumPy reference pipeline + class plot
├── board_link.py                                   # Faculty serial link client (ports/ping/info/stream/save/dump)
├── team_audio.py                                   # Faculty audio generator (DO NOT EDIT)
├── classifier.py                                   # Mission 5 nearest-centroid classifier
├── label.py                                        # Mission 4 frame labelling
├── data/
│   ├── speech_pool.npz                             # Faculty speech pool (DO NOT EDIT)
│   └── team05_dataset.npz                          # Team 5 labelled dataset
├── experiments/
│   ├── mission1/                                   # Mission 1 experiment scripts
│   ├── mission2/                                   # Mission 2 experiment scripts
│   ├── mission3/
│   │   └── m3_compute.py                           # Mission 3 CLI: `verify`, `sim`, and `board`
│   ├── mission4/
│   │   └── m4_loss.py                              # Mission 4 loss accounting CLI
│   └── mission5/
│       └── m5_shift.py                             # Mission 5 dataset shift CLI
├── firmware/
│   └── doorbell_board_starter/
│       ├── doorbell_board_starter.ino               # ESP32-S3 sketch
│       ├── features.h                               # Arya's optimized pure-C++ pipeline
│       └── partitions.csv                           # 16 MB flash partition table (9.8 MB spiffs/LittleFS)
├── reference/
│   ├── features_starter.h                           # Untouched starter features.h (for before/after benchmarks)
│   └── doorbell_board_starter_orig.ino              # Untouched starter sketch backup
├── tools/
│   ├── bench_features.cpp                           # Laptop g++ harness for starter & fast features.h
│   └── sim_board.py                                 # Protocol simulator backed by compiled C++ binaries
├── tests/
│   ├── test_mission3.py                             # Pytest suite (audio, quantise, NumPy, C++ <= 0.05 dB, sim)
│   ├── test_mission4.py                             # Mission 4 loss accounting tests
│   └── test_mission5.py                             # Mission 5 classifier and shift tests
├── docs/                                            # Mission reports and documentation
├── plots/                                           # Generated PNG plots
└── results/                                         # Timestamped CSV measurement logs
```

---

## 2. Offline Verification (No Hardware Needed)

Run everything cleanly from the repository root (`edge_ai_assignment2/`):

```powershell
# 1. Run automated pytest suite (audio, quantise, NumPy, C++ <= 0.05 dB, SimBoard)
python -m pytest -v

# 2. Run full Mission 3 verification across all 144 Team 5 clips + generate CSVs & plots
python -m experiments.mission3.m3_compute verify

# 3. Run protocol-accurate simulation (exercises Board.stream path without hardware)
python -m experiments.mission3.m3_compute sim
```

---

## 3. Arduino IDE Settings (ESP32-S3-DevKitC-1 N16R8)

Before flashing either `reference/features_starter.h` (Friday slot) or `firmware/doorbell_board_starter/features.h` (Saturday slot):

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
   - Temporarily copy `reference/features_starter.h` to `firmware/doorbell_board_starter/features.h` (backing up your fast copy first), flash the board, then restore your fast `firmware/doorbell_board_starter/features.h` right after.
   - Run:
     ```powershell
     python -m experiments.mission3.m3_compute board --port <USB_PORT> --com-port <COM_PORT> --phase starter
     ```
   - Note: `starter` takes ~50–100 ms/frame (~25–50 s for 10 s), so `stream()` may finish waiting before `'S'` arrives. `m3_compute.py` logs `"no summary: the board fell behind"` safely and waits for `PING` before starting the second port (press **RST** if needed).
3. **Saturday Midday Slot (Fast `features.h` verification + speed sweep):**
   - Flash the board with the optimized `firmware/doorbell_board_starter/features.h`.
   - Run:
     ```powershell
     python -m experiments.mission3.m3_compute board --port <USB_PORT> --phase fast
     ```
   - This automatically checks every returned feature vector against NumPy (`<= 0.05 dB` assertion), records `compute_us` & `lag_s`, sweeps `speed` (`1, 2, 4, 8, 16, 0`) for `feat=False` vs `feat=True`, and tests `25ms/10ms` (`hop=160`) and `13 MFCCs`.
4. Copy the numbers from `results/mission3/m3_board_*.csv` into Section 5B of `docs/missions/mission3_report.md`.
