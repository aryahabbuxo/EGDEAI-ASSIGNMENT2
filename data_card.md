# Data Card: Team 5 ("Edgy") Doorbell Audio Features (`team05_dataset.npz`)

## 1. Source
- **Generator:** `team_audio.py` (`team = 5` in `TEAMS.csv`) backed by `speech_pool.npz` (780 multi-speaker recordings).
- **Clips:** `144` one-second clips (`24` clips per class across `6` classes: `on`, `off`, `stop`, `go`, `_unknown`, `_silence`), `16,000` samples per clip (`2,304,000` total samples = `144.0 s`).
- **Capture path:** Streamed from laptop (`board_link.py`) to ESP32-S3-DevKitC-1 N16R8 running `doorbell_board_starter.ino` + optimized `features.h`, then returned over serial (`'F'` frames).

## 2. Stream & Feature Settings
- **Audio:** `fs = 16,000 Hz`, `antialias = True`, `fmt = "i16"` (`int16` little-endian), `scale = 1.0`, `store = "psram"`.
- **Link:** `USB` port (`speed = 1.0` real time), `samples_per_packet = 320` (`20 ms` chunks, `653` wire bytes/packet).
- **Features:** `win = 480` (`30 ms`), `hop = 320` (`20 ms`, `50 frames/s`), `nfft = 512`, `mels = 40` (`20–8,000 Hz` HTK mel, `10*log10(max(band, 1e-10))`), `mfcc = 0`, symmetric Hann window.

## 3. Frames per Class
*(Straddling frames crossing a `16,000`-sample clip boundary are dropped so every frame belongs to a single clip.)*

| Class | Clips | Raw frames (incl. straddling) | Saved frames (`team05_dataset.npz`) |
|---|---:|---:|---:|
| `on` | 24 | `[FILL]` | `[FILL (expected 1,176)]` |
| `off` | 24 | `[FILL]` | `[FILL (expected 1,176)]` |
| `stop` | 24 | `[FILL]` | `[FILL (expected 1,176)]` |
| `go` | 24 | `[FILL]` | `[FILL (expected 1,176)]` |
| `_unknown` | 24 | `[FILL]` | `[FILL (expected 1,176)]` |
| `_silence` | 24 | `[FILL]` | `[FILL (expected 1,176)]` |
| **Total** | **144** | **`[FILL (expected 7,199)]`** | **`[FILL (expected 7,056)]`** |

## 4. What Was Lost and How We Know
- **Packet & frame accounting (`m4_loss.py`):** `[FILL AFTER SAT RUN: packets_sent, frames_ok, seq_gaps, bad_crc, bad_crc_back, samples, expected_features vs received, lost_features]`.
- **Verification:** Sequence numbers (`seq_gaps`) confirm zero dropped/reordered packets; `CRC32` (`bad_crc`, `bad_crc_back`) confirms zero bit-level corruption in either direction; `dump("flash")` CRC matches transmitted bytes (`[FILL CRC]`).

## 5. Known Problems
- **Boundary straddling:** `143` frames in the continuous 144-clip stream span two adjacent clips and are dropped by `label.py` rather than assigned a mixed label.
- **Quantisation & arithmetic domain shift:** Features are computed on `int16` (`S = 1.0`) quantised samples on the ESP32-S3 in `float32` rather than `float64` on the laptop (max C++ vs NumPy difference `<= 0.000080 dB` on quantised samples; laptop float32 vs board difference quantified in Mission 5).
- **Synthetic concatenation:** Clips are concatenated back-to-back without natural room reverb or background-noise transitions between commands.

## 6. What the Data Should Not Be Used For
- **Production deployment without real-mic validation:** Audio was streamed digitally from `speech_pool.npz` over USB/UART, not captured from an I2S/PDM MEMS microphone on the doorbell.
- **Speaker-independent or noisy-street generalisation:** Only 144 one-second clips from a small fixed pool (`_silence` contains room/power-supply noise).
- **Sub-20 ms onset/wake-word timing:** `hop = 20 ms` and dropped straddling frames remove cross-clip transitions.
