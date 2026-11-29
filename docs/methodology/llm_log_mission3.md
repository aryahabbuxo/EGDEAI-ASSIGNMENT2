# Mission 3 LLM Log — Arya Habbu (Team 5: Edgy)

## Entry 1: Pre-Mission 3 Question (Required by README Section 2 & Mission 3)

- **Prompt:** *"How long does a 512-point FFT take on an ESP32-S3?"*
- **Summary of LLM Answer (logged before measuring on board):**
  - The ESP32-S3 has dual Xtensa LX7 cores running at up to 240 MHz with a single-precision hardware FPU (and vector/SIMD instructions used by ESP-DSP).
  - A **naive DFT** using `cosf()`/`sinf()` inside the loop (`~123k` trig evaluations for `nfft=512, win=480`) will take tens of milliseconds (`~40–120 ms`), exceeding a `20 ms` real-time frame hop.
  - A **pure-C++ radix-2 FFT** with precomputed twiddle tables and bit-reversal typically takes roughly **`150–600 microseconds` (`0.15–0.6 ms`)** at 240 MHz in `float32`.
  - Using **ESP-DSP (`dsps_fft2r_fc32`)** with SIMD/assembly optimization can bring a 512-point complex/real FFT down to roughly **`40–120 microseconds`**.
- **Board Verification Plan (README rule: "The board is the judge"):**
  - Compare starter `features.h` (`compute_us`) on Friday vs our pure-C++ radix-2 FFT + sparse mel `features.h` on Saturday via `python -m experiments.mission3.m3_compute board`.

## Entry 2: Optimization Strategy Hints (Mission 3)

- **Question:** *"What algorithmic bottlenecks exist in starter `features.h` and how can I speed it up in pure C++ while keeping all outputs within 0.05 dB of NumPy?"*
- **Hints Used & Implemented:**
  1. Replace the `O(nb * win)` textbook DFT (`123,360` `cosf`/`sinf` calls) with an in-place radix-2 Cooley-Tukey DIT FFT (`9 * 256 = 2,304` butterflies for `nfft=512`) using bit-reversal and twiddle tables precomputed once in `begin()`.
  2. Window and zero-pad directly into bit-reversed indices in a single pass.
  3. Store only the contiguous non-zero bin range `[mel_start[m], mel_start[m] + mel_len[m])` per mel triangle instead of multiplying all `257` bins by `0.0f` for 40 bands.
  4. Precompute `window`, twiddles, and mel weights in `double` during `begin()` so `float32` runtime error stays `< 0.0002 dB` (verified at `0.000080 dB` max diff across 7,056 frames).

- **What the board showed:** the starter measured 1,863 ms per frame on the ESP32-S3, 15-47x slower than the 40-120 ms estimate in Entry 1, so the board proved that claim wrong. The fast version's estimate held (571 us measured for the whole frame).

## Entry 3: Reading the board results and drafting the analysis (AI assistant)

- **Prompt:** the board result CSVs were pasted and the assistant was asked to check the report against the brief.
- **How it was used:** to fill the board tables, to point out that the prediction gap needed explaining, to read the speed sweep (the pipe, not the compute, is the limit from 8x real time), and to draft analysis wording.
- **Verification:** every number in section 5B of the report was checked against `results/mission3/m3_board_20261128_170930.csv` and `results/mission3/m3_board_20261128_171506.csv`. The double-precision explanation for the starter's slowness is a hypothesis and was not measured separately.
