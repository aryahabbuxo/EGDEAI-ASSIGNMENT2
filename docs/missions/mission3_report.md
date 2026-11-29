# Mission 3 Record: Features on the Board

**Team 5 (Edgy)** | AI255TBD Edge AI, Module 2 ("The Doorbell's Ears")
**Role Rotation (Mission 3):** Builder: **Arya Habbu** | Measurer: Bhavanish | Skeptic: Kanishk | Scribe: Anushka

> **Status:** All offline NumPy, C++ compilation, accuracy verification (`<= 0.05 dB` across all 144 Team 5 clips), bandwidth math, and protocol-simulation tests are **complete and verified**. Physical ESP32-S3 hardware measurements (starter and fast, native USB port) are in section 5B; the COM/UART port was not run.

---

## 1. Aim

Implement the exact handout feature pipeline in NumPy (`features_np.py`), measure whether the starter `features.h` runs fast enough on the ESP32-S3-DevKitC-1 N16R8 within the real-time frame budget (`20 ms` at `16 kHz` / `320`-sample hop), optimize `firmware/doorbell_board_starter/features.h` so every output stays within `0.05 dB` of NumPy on the same quantised samples, identify the bottleneck (`pipe` vs `compute`), and quantify the speed/bandwidth trade-offs of `25 ms / 10 ms` framing and `13 MFCCs`.

## 2. Background

- **Feature recipe (6 steps):** whole frames of `win=480` (`30 ms`) with `hop=320` (`20 ms`) at `fs=16,000 Hz`; symmetric Hann window (`np.hanning`); zero-pad to `nfft=512`; power spectrum `P[k] = |X[k]|^2 / nfft` for `k = 0..256`; `40` HTK mel triangular filters from `20 Hz` to `fs/2` (`8,000 Hz`); `10*log10(max(band, 1e-10))`; optional orthonormal DCT-II keeping the first `mfcc` coefficients.
- **Starter bottleneck (`reference/features_starter.h`):** `dft()` evaluates the textbook DFT sum directly inside `compute()`, looping `k = 0..256` and `n = 0..479`. That executes `257 * 480 = 123,360` iterations per frame, calling `cosf()` and `sinf()` `123,360` times each per frame, followed by a dense `40 * 257 = 10,280`-MAC mel filterbank loop (where ~97% of weights are `0.0f`).
- **Return wire framing (`board_link.py` / `doorbell_board_starter.ino`):** each `'F'` packet carries `9` header bytes + `4` `first_sample` + `4` `compute_us` + `4 * out_dim` float32 values + `4` CRC32 bytes = `21 + 4 * out_dim` bytes (`181 B` for `40` log-mels, `73 B` for `13` MFCCs).

## 3. Prediction

Written from code inspection and arithmetic before measuring:

1. **Starter `compute_us` & `lag_s`:** calling `cosf()` + `sinf()` `123,360` times per frame on a 240 MHz ESP32-S3 will take roughly `40,000–120,000 us` (`40–120 ms`) per frame, missing the `20,000 us` (`20 ms`) frame budget by `2–6x`. Consequently `lag_s` will grow linearly over a 10 s `speed=1` stream (`+10 s` to `+50 s` behind real time).
2. **Optimized `features.h`:** replacing the textbook DFT with bit-reversal + an in-place 512-point radix-2 DIT FFT (`9 * 256 = 2,304` butterflies, `0` trig calls per frame) plus a sparse mel table (~300 non-zero weights vs `10,280`) should reduce `compute_us` well under `1,000 us` (`< 1 ms`), giving `> 20x` headroom inside the `20 ms` budget and keeping `lag_s` flat near `0`.
3. **Numerical agreement:** computing window, twiddles, and mel edges in `double` during `begin()` and avoiding `O(N)` DFT accumulation drift keeps the worst-case difference against NumPy well below `0.05 dB`.
4. **Return bandwidth (`bytes/s` back):**
   - Baseline (`40` log-mels, `hop=320`, `50 fps`): `50 * 181 = 9,050 bytes/s`
   - `25 ms / 10 ms` (`40` log-mels, `win=400`, `hop=160`, `100 fps`): `100 * 181 = 18,100 bytes/s` (exceeds `115,200` baud UART capacity of `11,520 B/s`, fits native USB and `921,600` baud UART)
   - `13 MFCCs` (`hop=320`, `50 fps`): `50 * 73 = 3,650 bytes/s`

## 4. Method

1. Implemented `features_np.py` matching the 6-step recipe and plotted one 1-second clip per class (`on`, `off`, `stop`, `go`, `_unknown`, `_silence`) for Team 5.
2. Rewrote `firmware/doorbell_board_starter/features.h` while preserving `FeatCfg` and `FeaturePipeline` signatures:
   - Precomputed symmetric Hann `window[win]` in `double`
   - Precomputed `bitrev[nfft]` and twiddle tables `tw_re[nfft/2]`, `tw_im[nfft/2]` in `double`
   - In-place radix-2 Cooley-Tukey DIT `fft()` (`2,304` butterflies for `nfft=512`, `0` trig calls in `compute()`)
   - Sparse mel filterbank (`mel_start[m]`, `mel_len[m]`, `mel_off[m]`, `mel_w[]`) skipping all zero weights
3. Built `tools/bench_features.cpp` (`g++ -O2 -static -std=c++17`) and `experiments/mission3/m3_compute.py` to:
   - Verify every output across all 144 Team 5 clips (`7,056` frames at 20 ms hop; `14,112` frames at 10 ms hop) against `features_np.py` on identical quantised samples (`i16`, `i8`, `f32`).
   - Benchmark starter vs fast C++ latency on laptop and simulate the serial protocol (`tools/sim_board.py`).
   - Run the live hardware suite on the ESP32-S3 over the native USB port (COM3) only. Baseline: the faculty `reference/features_starter.h` was copied over `firmware/doorbell_board_starter/features.h`, flashed, and run with `python -m experiments.mission3.m3_compute board --port COM3 --phase starter`. Then the fast `features.h` was restored, flashed, and run with `python -m experiments.mission3.m3_compute board --port COM3 --phase fast` (accuracy check, speed sweep with `feat` off and on, `25 ms / 10 ms`, `13 MFCCs`). Arduino Tools: ESP32S3 Dev Module, USB CDC On Boot = Enabled, PSRAM = OPI PSRAM, Flash Size = 16MB, custom `partitions.csv` in the sketch folder (`spiffs` partition 0x960000, `fs_total` = 9,830,400).

## 5. Observations

### A. Verified Offline & Laptop C++ Measurements (`python -m experiments.mission3.m3_compute verify`)

| Config | Format / Scale | Clips / Frames | Starter max \|diff\| (dB) | Fast max \|diff\| (dB) | Fast mean \|diff\| (dB) | Pass (`<= 0.05 dB`) |
|---|---|---:|---:|---:|---:|---|
| `baseline_mel40` (`480/320/512`) | `i16`, `S=1.0` | 144 / 7,056 | 0.005756 | **0.000080** | 0.000002 | **PASS** |
| `baseline_mel40` (`480/320/512`) | `i8`, `S=1.0` | 144 / 7,056 | 0.004028 | **0.000050** | 0.000002 | **PASS** |
| `baseline_mel40` (`480/320/512`) | `i8`, `S=0.35` | 144 / 7,056 | 0.003243 | **0.000053** | 0.000002 | **PASS** |
| `baseline_mel40` (`480/320/512`) | `f32`, `S=1.0` | 144 / 7,056 | 0.005745 | **0.000061** | 0.000002 | **PASS** |
| `hop10ms_mel40` (`400/160/512`) | `i16`, `S=1.0` | 144 / 14,112 | 0.005272 | **0.000080** | 0.000002 | **PASS** |
| `mfcc13` (`480/320/512`, 13) | `i16`, `S=1.0` | 144 / 7,056 | 0.002750 | **0.000122** | 0.000006 | **PASS** |
| `fs8k_mel40` (`240/160/256`) | `i16`, `S=1.0` | 144 / 7,056 | 0.021507 | **0.000198** | 0.000002 | **PASS** |

Laptop C++ (`g++ -O2`) `compute()` latency and return wire rate:

| Config | Frame budget (us) | Starter avg (us) | Fast avg (us) | Speedup | Bytes/frame back | Return rate (B/s) |
|---|---:|---:|---:|---:|---:|---:|
| `baseline_mel40` | 20,000.0 | 4,697.09 | 13.15 | 357.1x | 181 | 9,050.0 |
| `hop10ms_mel40` | 10,000.0 | 3,991.39 | 13.16 | 303.2x | 181 | 18,100.0 |
| `mfcc13` | 20,000.0 | 4,936.36 | 15.02 | 328.6x | 73 | 3,650.0 |
| `fs8k_mel40` | 20,000.0 | 1,268.71 | 5.97 | 212.5x | 181 | 9,050.0 |

Generated evidence plots:

![Log-mel features of one clip per class (NumPy)](../../plots/mission3/mission3_numpy_logmel_classes.png)

![Fast C++ against NumPy, difference in dB](../../plots/mission3/mission3_cpp_vs_numpy_diff.png)

![Laptop speed-up and return bandwidth](../../plots/mission3/mission3_speedup_and_bandwidth.png)

### B. ESP32-S3 Board Measurements (Friday & Saturday Board Slots)

**Early board datapoint (from Mission 1, starter `features.h`, 16 kHz int16, 40 mel, win 480 / hop 320, speed = 1, UART port at 2 Mbaud, 1 s of silence):** the board returned only **6 of 49** feature frames and `compute_us` was about **1,850,000 us per frame**, so `lag_s` grew steadily and no CRC errors were seen. Against the 20,000 us frame budget that is roughly **92x too slow**, which matches the prediction that the textbook DFT cannot keep up on the board. This is a single indicative run on all-zero input; the proper starter and fast measurements are in the table below.

Measured on the ESP32-S3 (native USB port, COM3), 16 kHz int16, `win=480 / hop=320 / nfft=512 / mels=40` unless stated. Raw results: `results/mission3/m3_board_20261128_170930.csv` (starter) and `results/mission3/m3_board_20261128_171506.csv` (fast). Plot: `plots/mission3/mission3_board_timing_20261128_171506.png`. Single-port plan: the COM/UART port was not run.

| Run | Port | Config | `feat` | `speed` | `avg_us` | `max_us` | `lag_s` (end) | `lost_features` | Max \|board - NumPy\| (dB) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Starter 10 s | USB (COM3) | `baseline_mel40` | True | 1.0 | 1,863,402 | 1,911,557 | 29.56 | 483 (16 of 499 returned) | n/a |
| Starter 10 s | COM | `baseline_mel40` | True | 1.0 | not run (single-port plan) | - | - | - | n/a |
| Fast 10 s check | USB (COM3) | `baseline_mel40` | True | 1.0 | 571 | 620 | 0.016 | 0 (499 of 499) | 4.6e-05 (<= 0.05 OK) |
| Speed sweep | USB (COM3) | `baseline_mel40` | False | 4 (max zero-loss) | 0 | 0 | 0.0 | 0 | n/a |
| Speed sweep | USB (COM3) | `baseline_mel40` | True | 4 (max zero-loss) | 570 | 607 | 0.009 | 0 | n/a |
| `25 ms / 10 ms` | USB (COM3) | `hop10ms_mel40` | True | 1.0 | 582 | 619 | 0.011 | 0 (998 of 998) | 5.0e-05 (<= 0.05 OK) |
| `13 MFCCs` | USB (COM3) | `mfcc13` | True | 1.0 | 598 | 636 | 0.016 | 0 (499 of 499) | 9.2e-05 (<= 0.05 OK) |

Full speed sweep (fast `features.h`, 10 s of audio, native USB):

| `speed` | `feat=False`: seq gaps / bad CRC | `feat=True`: frames returned / lost | `feat=True`: seq gaps / bad CRC | `feat=True` avg / max us |
|---:|---|---|---|---|
| 1 | 0 / 0 | 499 / 0 | 0 / 0 | 570 / 612 |
| 2 | 0 / 0 | 499 / 0 | 0 / 0 | 570 / 613 |
| 4 | 0 / 0 | 499 / 0 | 0 / 0 | 570 / 607 |
| 8 | 270 / 135 | 136 / 363 | 344 / 181 | 897 / 1,579 |
| 16 | 420 / 195 | 66 / 433 | 0 / 160 | 786 / 1,822 |
| 0 (max) | 423 / 193 | 65 / 434 | 434 / 179 | 844 / 1,727 |

![Board speed sweep: lost features against stream speed, feat off and on](../../plots/mission3/mission3_board_timing_20261128_171506.png)

Note on the plot: the `feat=False` line sits at 0 because no features are expected in that mode, so "lost features" is always 0. It does not mean nothing was lost: the table above shows sequence gaps and bad CRCs from 8x upwards even with features off.

## 6. Analysis

- **Why the optimization matches NumPy better than the starter (`0.000080 dB` vs `0.005756 dB`):**
  1. The starter computed `window[n]` using `cosf()` (`float32`), whereas our `begin()` computes `window`, `tw_re`/`tw_im`, and `mel_w` in `double` precision before casting to `float`.
  2. A 512-point radix-2 FFT has `log2(512) = 9` stages of additions instead of summing `480` terms sequentially in `float32`, eliminating `O(N)` floating-point accumulation drift.
- **Arithmetic reduction per frame (`nfft=512`, `win=480`, `mels=40`):**
  - Trig calls in `compute()`: `246,720` (`cosf` + `sinf`) -> **`0`**
  - Complex butterflies: `123,360` DFT MACs -> **`2,304`** radix-2 butterflies
  - Mel filterbank MACs: `10,280` -> **`~312`** sparse non-zero MACs (~`33x` reduction)
- **Bottleneck & Trade-offs (`25 ms / 10 ms` vs `13 MFCCs`):**
  - Switching `win=480/hop=320` to `win=400/hop=160` (`25 ms / 10 ms`) halves the compute budget from `20 ms` to `10 ms` and doubles output rate from `50 fps` (`9,050 B/s`) to `100 fps` (`18,100 B/s`), while per-frame FFT cost stays constant (`nfft=512`).
  - Enabling `13 MFCCs` adds only a small `13 x 40 = 520`-MAC DCT matrix multiply (leaving per-frame laptop C++ time around `12–13 us`), while shrinking return bandwidth by `2.48x` (`9,050 B/s` -> `3,650 B/s`).

- **On the board (measured):**
  - Starter `features.h`: 1,863,402 us per frame, about **93x over** the 20,000 us budget. Only 16 of 499 frames came back and the lag grew to 29.6 s.
  - Fast `features.h`: 571 us per frame (max 620 us), about **35x inside** the budget, with 499 of 499 frames and zero lost. That is a **3,263x** speed-up over the starter on the board, and every output is within 4.6e-05 dB of NumPy on the same quantised samples (limit 0.05 dB).
  - 25 ms / 10 ms: 582 us against a 10,000 us budget (17x margin), output rate doubles to 18,100 B/s. 13 MFCCs: 598 us, return rate falls to 3,650 B/s.
- **Prediction against measurement (starter):** we predicted `40–120 ms` per frame (about `0.16–0.49 us` per trig call). The board measured **1,863 ms** per frame, `15–47x` slower than predicted. Dividing by the `246,720` trig calls per frame gives about `7.6 us` (roughly `1,800` cycles at 240 MHz) per call, so our per-call estimate was far too optimistic. A likely cause, not separately measured, is that `cosf`/`sinf` in the C library work in double precision internally and the ESP32-S3 has a single-precision FPU only, so double arithmetic runs in software. This is why "the board is the judge": the laptop figure (`4,697 us`) is about `400x` smaller than the board figure, so a laptop benchmark alone would have badly under-estimated the problem. The fast version's prediction (`< 1,000 us`, `> 20x` headroom) held: measured `571 us`, `35x` headroom.
- **Limitation:** the brief asks to compare the starter on the USB and COM ports. Only the native USB port was measured, so that comparison is not reported.
- **Bottleneck (speed sweep):** the highest speed with zero loss is **4x real time both with features off and with features on**. At 8x, sequence gaps and bad CRCs already appear with features off, so the **pipe (the receive path and link) is the bottleneck**, not the compute. Compute only needs about 570 us per frame, and the frame budget at 4x real time is still 5,000 us.

## 7. What We Learnt

1. Never evaluate trigonometric functions (`cosf`/`sinf`) inside real-time DSP inner loops when twiddle factors depend only on fixed `nfft`.
2. Sparse representation of triangular mel filterbanks eliminates >96% of multiply-adds with zero accuracy loss.
3. Comparing board output against NumPy **on the exact same quantised samples (`xhat`)** cleanly isolates arithmetic error (`< 0.0002 dB` here) from quantisation error (Mission 5).
4. A prediction from code inspection can be off by an order of magnitude: the starter ran `15–47x` slower on the board than we predicted, which a laptop benchmark would not have shown. Measure on the target.
5. After the fix, compute uses only about `3%` of the `20 ms` budget (`571 us`). The limit is the pipe: at `8x` real time packets are already lost with features off, so the highest zero-loss speed is `4x` both with and without features.
6. Read loss from `seq_gaps` and `bad_crc`, not only from `lost_features`: with features off, `lost_features` stays at `0` even while packets are being dropped.

## 8. LLM Log

Full log: `docs/methodology/llm_log_mission3.md` (reproduced here).

**Entry 1: pre-Mission 3 question (logged before measuring on the board)**
- **Prompt:** "How long does a 512-point FFT take on an ESP32-S3?"
- **Answer summary:** the ESP32-S3 has dual 240 MHz cores with a single-precision FPU. A naive DFT with `cosf`/`sinf` in the loop (about `123k` trig evaluations for `nfft=512`, `win=480`) would take tens of milliseconds (`40-120 ms`), missing the `20 ms` hop. A pure-C++ radix-2 FFT with precomputed twiddles typically takes `150-600 us`, and ESP-DSP can reach `40-120 us`.
- **What the board showed:** the starter measured **1,863 ms** per frame, `15-47x` slower than the LLM's `40-120 ms`, so the board proved this claim wrong. The fast version's estimate held: `571 us` measured for the whole frame (window, FFT, mel, log).

**Entry 2: optimization hints**
- **Question:** "What algorithmic bottlenecks exist in starter `features.h` and how can I speed it up in pure C++ while keeping all outputs within 0.05 dB of NumPy?"
- **Hints used:** replace the textbook DFT with an in-place radix-2 FFT (`2,304` butterflies) with bit-reversal and twiddle tables built once in `begin()`; window and zero-pad in one pass; store only the non-zero range of each mel triangle; compute window, twiddles and mel weights in `double` in `begin()`.
- **Verification:** all outputs compared against NumPy on the same quantised samples: `0.000080 dB` worst case on the laptop (`7,056` frames) and `0.000046 dB` on the board.

**Entry 3: reading the board results and drafting the analysis (AI assistant)**
- **Prompt:** the board result CSVs were pasted and the assistant was asked to check the report against the brief.
- **How it was used:** to fill the board tables, to point out that the prediction gap needed explaining, to read the speed sweep (the pipe, not the compute, is the limit from `8x`), and to draft analysis wording.
- **Verification:** every number in section 5B was checked against `results/mission3/m3_board_20261128_170930.csv` and `results/mission3/m3_board_20261128_171506.csv`. The double-precision explanation for the starter's slowness is a hypothesis and was not measured separately.
