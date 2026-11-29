# Data Card: Team 5 ("Edgy") Doorbell Audio Features (`data/team05_dataset.npz`)

## 1. Source
- **Generator:** `team_audio.py` (`team = 5` in `TEAMS.csv`) backed by `data/speech_pool.npz` (780 multi-speaker recordings).
- **Clips:** `144` one-second clips (`24` clips per class across `6` classes: `on`, `off`, `stop`, `go`, `_unknown`, `_silence`), `16,000` samples per clip (`2,304,000` total samples = `144.0 s`).
- **Capture path:** Streamed from laptop (`board_link.py`) to ESP32-S3-DevKitC-1 N16R8 running `firmware/doorbell_board_starter/doorbell_board_starter.ino` + optimized `firmware/doorbell_board_starter/features.h`, then returned over serial (`'F'` frames).

## 2. Stream & Feature Settings
- **Audio:** `fs = 16,000 Hz`, `antialias = True`, `fmt = "i16"` (`int16` little-endian), `scale = 1.0`, `store = "psram"`.
- **Link:** native `USB` port (`speed = 1.0` real time), `samples_per_packet = 320` (`20 ms` chunks, `653` wire bytes/packet). Recorded 28 Nov 2026; sketch commit `d1f247a` (with the label-shift fix).
- **Features:** `win = 480` (`30 ms`), `hop = 320` (`20 ms`, `50 frames/s`), `nfft = 512`, `mels = 40` (`20–8,000 Hz` HTK mel, `10*log10(max(band, 1e-10))`), `mfcc = 0`, symmetric Hann window.

## 3. Frames per Class
*(Raw frames are counted by the clip each frame starts in. Straddling frames crossing a `16,000`-sample clip boundary are dropped so every frame belongs to a single clip: 49 frames per clip. `_silence` has 1,199 raw frames because the last clip has no next clip to straddle.)*

| Class | Clips | Raw frames (incl. straddling) | Saved frames (`data/team05_dataset.npz`) |
|---|---:|---:|---:|
| `on` | 24 | 1,200 | 1,176 |
| `off` | 24 | 1,200 | 1,176 |
| `stop` | 24 | 1,200 | 1,176 |
| `go` | 24 | 1,200 | 1,176 |
| `_unknown` | 24 | 1,200 | 1,176 |
| `_silence` | 24 | 1,199 | 1,176 |
| **Total** | **144** | **7,199** | **7,056** |

## 4. What Was Lost and How We Know
- **Packet & frame accounting (`experiments/mission4/m4_loss.py`, `results/mission4/m4_board_20261128_221459.csv`):** `packets_sent = 7,200`, `frames_ok = 7,201` (7,200 data packets + the END frame), `seq_gaps = 0`, `bad_crc = 0`, `bad_crc_back = 0`, `dup = 0`, `uart_errors = 0`, `samples = 2,304,000`, `expected_features = 7,199`, received `7,199`, `lost_features = 0`. **Nothing was lost.**
- **How we know the checks work:** the same run with `skip=(10, 11, 200)` reported exactly `seq_gaps = 3` and `samples = 2,303,040` (960 fewer), with `bad_crc = 0`. With the label-shift fix, every later `first_sample` stayed on the true timeline (shift `0`); the 5 frames whose window touched the missing audio were dropped.
- **Verification:** sequence numbers (`seq_gaps`, `dup`) rule out missing, repeated or reordered packets; CRC32 (`bad_crc` on the board, `bad_crc_back` on the laptop) rules out corrupted packets in either direction. The board's features match NumPy on the same quantised samples to `0.000061 dB` (limit `0.05 dB`). Flash copy (Mission 2 record, `docs/missions/mission2_record.md` §5.6–5.7): the full 144-clip recording (4,608,000 bytes, 16 kHz int16, antialias on) was saved with `SAVE`, the board was unpowered for about 10 s, and `dump("flash")` returned all 4,608,000 bytes with CRC32 `b6167c08`, equal to the original payload and identical byte for byte. On 28 Nov 2026, after re-flashing the sketch, `crc("flash")` still reported `n = 4,608,000`, CRC `b6167c08`.

## 5. Known Problems
- **Boundary straddling:** `143` frames in the continuous 144-clip stream span two adjacent clips and are dropped by `label.py` rather than assigned a mixed label.
- **Quantisation & arithmetic domain shift:** Features are computed on `int16` (`S = 1.0`) quantised samples on the ESP32-S3 in `float32` rather than `float64` on the laptop (board vs NumPy on the same quantised samples: max `0.000061 dB` over all 7,056 saved frames; laptop float32 vs board difference quantified in Mission 5).
- **Synthetic concatenation:** Clips are concatenated back-to-back without natural room reverb or background-noise transitions between commands.
- **Loss at higher speeds:** the dataset was recorded at real time. Streaming at 6x real time or faster on USB with features on loses and corrupts packets (`seq_gaps`, `bad_crc` above 0); a dataset recorded that way would have missing frames.

## 6. What the Data Should Not Be Used For
- **Production deployment without real-mic validation:** Audio was streamed digitally from `data/speech_pool.npz` over USB/UART, not captured from an I2S/PDM MEMS microphone on the doorbell.
- **Speaker-independent or noisy-street generalisation:** Only 144 one-second clips from a small fixed pool (`_silence` contains room/power-supply noise).
- **Sub-20 ms onset/wake-word timing:** `hop = 20 ms` and dropped straddling frames remove cross-clip transitions.
