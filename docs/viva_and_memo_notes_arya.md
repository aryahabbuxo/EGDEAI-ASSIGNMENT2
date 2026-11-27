# Arya's Commitment Memo Inputs & Viva Drill Prep (Team 5: Edgy)

## 1. Commitment Memo Lines (Arya's Section, Roadmap Page 2 & 11)

- **Feature settings:** `win = 480` samples (`30 ms`), `hop = 320` samples (`20 ms`, `50 frames/s`), `nfft = 512`, `mels = 40` HTK mel bands (`20 Hz` to `8,000 Hz`), `mfcc = 0`, `log floor = 1e-10` (`-100 dB`), symmetric Hann window.
- **Compute time against budget:**
  - Frame budget at `16 kHz`, `hop = 320`: `20,000 us` (`20 ms`).
  - Starter `features.h` (naive DFT with `123,360` `cosf`/`sinf` calls/frame): laptop C++ avg `4,697.09 us`; on ESP32-S3 `[FILL AFTER BOARD RUN — expected > 20,000 us, causing lag_s growth]`.
  - Fast `features.h` (2,304-butterfly radix-2 FFT + precomputed twiddles + sparse mel table): laptop C++ avg `13.15 us` (`357.1x` faster), worst-case error vs NumPy on all 144 clips = `0.000080 dB` (`<= 0.05 dB` limit); ESP32-S3 avg `[FILL AFTER BOARD RUN — expected < 1,000 us, > 20x margin inside 20 ms budget]`.
- **Bytes per second sent back:**
  - Each `'F'` packet = `9` header + `8` (`first_sample`, `compute_us`) + `4 * 40` (`float32[40]`) + `4` CRC32 = **`181 bytes/frame`**.
  - At `50 frames/s` (`hop = 20 ms`): **`9,050 bytes/s`**.

---

## 2. Viva Drill: "How does the design change when one number changes?"

*(Prepared for Sunday evening viva drill — without a laptop)*

1. **What changes if `fs = 8 kHz` instead of `16 kHz` (keeping `30 ms` win, `20 ms` hop)?**
   - Audio rate halves: `32,000 B/s` -> `16,000 B/s` (`i16`).
   - `win` halves (`480` -> `240`), `hop` halves (`320` -> `160`), `nfft` can drop from `512` to `256` (`8 * 128 = 1,024` butterflies instead of `2,304`, >2x faster FFT).
   - Frame rate (`50 fps`), compute budget (`20 ms`), and return bytes/s (`9,050 B/s`) stay **identical** if we keep `40` mel bands (`20 Hz..4,000 Hz`), though upper speech consonants (`4–8 kHz`) are lost and `antialias=True` is mandatory to stop the `5.6–7.4 kHz` regulator whine from folding into `0.6–2.4 kHz`.

2. **What changes if `fmt = int8` instead of `int16` (at `16 kHz`)?**
   - Audio rate halves: `32,000 B/s` -> `16,000 B/s`.
   - Storage for all 144 clips halves: `4,608,000 B` (`4.4 MiB`) -> `2,304,000 B` (`2.2 MiB`), fitting even a default 4 MB flash partition scheme with LittleFS room.
   - Feature compute time and return bandwidth (`9,050 B/s`) do **not** change (samples are dequantised to `float32` inside `pushSamples()`).
   - Quantisation noise floor rises by `~48 dB` (8 fewer bits * `~6 dB/bit`), corrupting quiet mel bands near silence unless `scale S < 1` is tuned carefully (risking clipping on loud words).

3. **What changes if `hop = 10 ms` (`160` samples) instead of `20 ms` (`320` samples)?**
   - Frame rate doubles (`50 fps` -> `100 fps`).
   - Compute budget per frame halves (`20 ms` -> `10 ms`), while per-frame FFT work (`nfft=512`) stays the same — so board CPU utilization doubles.
   - Return wire bandwidth doubles (`9,050 B/s` -> `18,100 B/s`), which **breaks** a `115,200` baud UART link (`11,520 B/s` max), though native USB and `921,600` baud UART still carry it.

4. **What changes if we use `COM` at `115,200` baud instead of native `USB` or `921,600` baud?**
   - Max UART byte capacity (10 bits/byte: 1 start + 8 data + 1 stop) is `11,520 B/s`.
   - `16 kHz int16` audio + 13-byte framing overhead needs `32,650 B/s` -> nearly `3x` over link capacity, so real-time `16 kHz i16` fails with buffer overflow / `seq_gaps` / timeout; only `8 kHz int8` (`~8,325 B/s`) fits at `speed=1`.
   - Even if audio arrived, sending `100 fps` (`18,100 B/s`) back would saturate the return link.
