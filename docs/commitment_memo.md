# One-Page Commitment Memo to the Client

**To:** Client (Smart Doorbell Team)  
**From:** Team 5 ("Edgy") — Kanishk Pundir, Kasireddy Venkata Bhavanish Reddy, Arya Habbu, Anushka Phookan  
**Date:** November 2026  
**Subject:** Recommended Acquisition, Storage, and Feature Pipeline for *The Doorbell's Ears*

---

1. **Sampling rate, filter, format, scale, and pre-hearing scale selection** *(Bhavanish)*  
   - **Chosen settings:** `fs = 16,000 Hz`, `antialias = True`, `fmt = int16`, `scale S = 1.0`.  
   - **Why & how the doorbell chooses `S` before hearing anything:** `[FILL FROM MISSION 2: 8 kHz aliasing whine frequency f -> 8,000 - f without filter; SQNR numbers for int16 vs int8; how a doorbell sets S from mic sensitivity / ADC full-scale / expected speech peak before hearing a word]`

2. **Port, speed, and margin over real time** *(Kanishk)*  
   - **Chosen link:** `[FILL FROM MISSION 1: USB vs COM, baud, measured throughput, margin over 32,650 B/s real-time 16 kHz i16 rate]`

3. **Recording storage, size, Tools settings, and room left** *(Kanishk)*  
   - **Storage & persistence:** `[FILL FROM MISSION 2: PSRAM live buffer + LittleFS /rec.bin on flash; 4,608,000 B (4.39 MiB) for 144 clips; exact Arduino Tools settings — ESP32S3 Dev Module, USB CDC On Boot: Enabled, PSRAM: OPI PSRAM, Flash Size: 16MB (128Mb), Partition Scheme: ...; fs_total and remaining free space]`

4. **Feature settings, compute time vs. budget, and bytes/s sent back** *(Arya)*  
   - **Feature settings:** `win = 480` (`30 ms`), `hop = 320` (`20 ms`, `50 frames/s`), `nfft = 512`, `mels = 40` HTK mel bands (`20–8,000 Hz`), `mfcc = 0`, `1e-10` log floor, symmetric Hann window.  
   - **Compute time vs. `20,000 us` (`20 ms`) budget:** Starter `features.h` = `[FILL BOARD]` us/frame (`4,697.09 us` on laptop); fast `features.h` (radix-2 FFT + sparse mel) = `[FILL BOARD]` us/frame (`13.15 us` on laptop, `<= 0.000080 dB` max error vs NumPy), leaving `[FILL]`x margin inside the `20 ms` budget.  
   - **Return bandwidth:** `181 bytes/frame` × `50 frames/s` = **`9,050 bytes/s`**.

5. **What was lost and how we know** *(Anushka)*  
   - **Loss accounting:** `[FILL FROM MISSION 4: packets_sent = 7,200, frames_ok = 7,200, seq_gaps = 0, bad_crc = 0, bad_crc_back = 0, samples = 2,304,000, lost_features = 0; verified with skip=(10, 11, 200) and label-shift fix; flash dump CRC match]`

6. **Laptop-against-board difference and whether it matters** *(Bhavanish)*  
   - **Domain shift & classifier:** `[FILL FROM MISSION 5: mean/worst dB diff float32 laptop vs board, quantisation vs board arithmetic breakdown, nearest-centroid accuracy on laptop vs board, and whether it matters]`

7. **The one thing most likely to break our design** *(Team)*  
   - `[FILL TOGETHER: e.g. wrong Arduino Tools partition/PSRAM setting, UART buffer overflow if falling back to 115,200 baud COM, or uncalibrated mic scale S clipping/underflowing in real deployment]`
