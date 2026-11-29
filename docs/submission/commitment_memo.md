# One-Page Commitment Memo to the Client

**To:** Client (Smart Doorbell Team)
**From:** Team 5 ("Edgy") — Kanishk Pundir, Kasireddy Venkata Bhavanish Reddy, Arya Habbu, Anushka Phookan
**Date:** November 2026
**Subject:** Recommended Acquisition, Storage, and Feature Pipeline for *The Doorbell's Ears*

---

1. **Sampling rate, filter, format, scale, and pre-hearing scale selection** *(Bhavanish)*
   - **Chosen settings:** `fs = 16,000 Hz`, `antialias = True`, `fmt = int16`, `scale S = 1.0`.
   - **Why & how the doorbell chooses `S` before hearing anything:** The 48 kHz reference contained a dominant 7,200 Hz component, which folded to 800 Hz when downsampled to 8 kHz without antialias filtering. Antialias filtering suppressed this alias. Int16 at scale 1.0 produced mean SQNR of 77.64 dB for word audio and 68.12 dB for silence, substantially higher than the tested fixed-scale Int8 configurations. We selected a fixed scale of 1.0 and Int16 based on the offline measurements and the intended audio representation. This is a fixed configuration, not adaptive pre-hearing calibration.

2. **Port, speed, and margin over real time** *(Kanishk)*
   - **Chosen link:** ESP32-S3 native USB (`/dev/ttyACM1`), tested at a nominal 2 Mbps setting. Maximum measured throughput was approximately 396,700 B/s, compared with 32,000 B/s raw for 16 kHz Int16 audio, approximately 12.4x the raw audio requirement in the maximum-throughput test. The controlled real-time test transmitted one second of 16 kHz Int16 audio in approximately 1.0017 seconds with zero reported CRC, length, sequence-gap, duplicate-frame or UART errors. The USB-UART bridge (`/dev/ttyACM0`) measured approximately 89,886 B/s at 921,600 baud; its real-time test was approximately 1.0073 seconds for one second of audio.

3. **Recording storage, size, Tools settings, and room left** *(Kanishk)*
   - **Storage & persistence:** The recording was buffered in PSRAM and saved to LittleFS as `/rec.bin`. The 144-clip recording is 4,608,000 bytes (approximately 4.39 MiB). Arduino configuration: ESP32S3 Dev Module, USB CDC On Boot enabled, OPI PSRAM, 16 MB flash, and the custom partition table in `firmware/doorbell_board_starter/partitions.csv` . The custom partition table contains a partition named `spiffs` with a size of 0x960000 bytes (9,830,400 bytes), which is used by the firmware's LittleFS storage. After the recording was saved, filesystem usage was 4,628,480 bytes, leaving approximately 5,201,920 bytes free. The recording was saved, the board was power-cycled, and the recording was dumped and verified byte-for-byte against the original.

4. **Feature settings, compute time vs. budget, and bytes/s sent back** *(Arya)*
   - **Settings:** `win = 480` (`30 ms`), `hop = 320` (`20 ms`, `50 frames/s`), `nfft = 512`, `mels = 40` HTK mel bands (`20–8,000 Hz`), `mfcc = 0`, log floor `1e-10`, symmetric Hann window.
   - **Compute vs `20,000 us` budget (measured on the ESP32-S3):** the faculty starter `features.h` took `1,863,402 us` per frame, about `93x` over budget (only `16` of `499` frames returned). Our fast `features.h` (radix-2 FFT, precomputed twiddle tables, sparse mel) takes `571 us` per frame (max `620 us`), about `35x` inside the budget, with `499` of `499` frames returned and a maximum difference of `0.000046 dB` from NumPy (limit `0.05 dB`). That is a `3,263x` speed-up on the board.
   - **Return bandwidth:** `181 B/frame` × `50 frames/s` = **`9,050 B/s`**.

5. **What was lost and how we know** *(Anushka)*
   - **Loss accounting (all 144 clips, native USB, real time):** `7,200` packets sent and all `7,200` received (`frames_ok = 7,201` includes the END frame), `seq_gaps = 0`, `bad_crc = 0` on the board and `0` on the way back, `samples = 2,304,000`, and all `7,199` feature frames returned (`lost_features = 0`). We know the checks work because a test run with packets 10, 11 and 200 deliberately withheld reported exactly `3` gaps and `960` missing samples. A lost packet can no longer shift the labels of later frames: after our sketch fix the shift is `0` samples on the board (the original sketch's code gives `960` when run on the laptop), and only the `5` frames that cover the missing audio are dropped.
   - **Margin before loss:** native USB stays loss-free up to `5x` real time with features on; the COM port at `921,600` baud is capped by the wire at `2.82x`, with no loss.
   - **Dataset:** `data/team05_dataset.npz`, `7,056` labelled frames (`1,176` per class); the `143` frames that straddle two clips are dropped.
   - **Flash copy survives a power cut:** the full 144-clip recording (`4,608,000` bytes) saved to flash, unpowered for about 10 s, and dumped back had CRC32 `b6167c08`, the same as the bytes we sent, and matched byte for byte (Mission 2 record §5.7). The same CRC was still in flash on 28 Nov after re-flashing the sketch.

6. **Laptop-against-board difference and whether it matters** *(Anushka)*
   - **Difference with our shipped settings (16 kHz, filter on, int16, S = 1):** the board's features differ from laptop features of the original audio by `0.0056 dB` on average and `0.12 dB` at worst, over all 7,056 labelled frames. The board's own arithmetic accounts for at most `0.000061 dB` of that; the rest is int16 quantisation.
   - **Does it matter?** No. A nearest-centroid classifier trained on laptop features gives the same test accuracy on board features as on laptop features (`85.4%` on our main split; identical on all 50 random splits we tried, average `79.8%`).
   - **What would make it matter:** int8 at S = 1 raises the quietest bands (mean `1.62 dB`, worst `17.0 dB`) and costs `8.3` accuracy points on average; int8 at S = 0.5 clips samples in 69 of the 144 clips; dropping the anti-alias filter at 8 kHz folds the 7,200 Hz component to 800 Hz (mean `8.37 dB`, worst `55.4 dB`) and drops accuracy from `63.2%` to `24.2%`. Details in the Mission 5 record.

7. **The one thing most likely to break our design** *(Team)*
   - The most likely failure is an incorrect board configuration, particularly a mismatched custom partition table or disabled/misconfigured PSRAM, which could prevent recording allocation or flash storage. A secondary risk is changing to the USB-UART bridge at an insufficient baud rate, which may not sustain the required audio rate. The fixed scale also needs validation with the actual microphone and deployment sound levels to avoid clipping or poor signal utilisation.
