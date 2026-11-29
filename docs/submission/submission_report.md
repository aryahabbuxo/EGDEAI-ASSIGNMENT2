# Mission 1  -  The Doorbell's Ears
## Team 5  -  Edge AI Module 2

### Aim
Investigate audio streaming bandwidth, communication throughput, packet overhead, real-time transmission feasibility and feature-return bandwidth between a laptop and the ESP32-S3 board.

### Background
The experiment used an ESP32-S3 DevKitC-1 N16R8. Two serial interfaces were identified on Linux: `/dev/ttyACM0`, connected through the QinHeng USB-to-serial (USB-UART) bridge, and `/dev/ttyACM1`, the ESP32-S3's native USB JTAG/serial interface. The board reported a CPU frequency of 240 MHz and 16 MB flash.

### Prediction
- Raw audio bandwidth should increase proportionally with sample rate and bytes per sample.
- At 16 kHz, the predicted raw bandwidth is 64,000 B/s for Float32, 32,000 B/s for Int16 and 16,000 B/s for Int8.
- With 320 samples per packet and 13 bytes of packet overhead, the predicted total transmission rates at 16 kHz are approximately 64,650 B/s for Float32, 32,650 B/s for Int16 and 16,650 B/s for Int8.
- At 115200 baud, assuming 10 transmitted bits per byte, the ideal UART payload capacity is 11,520 B/s. Therefore, none of the 16 kHz raw audio formats is expected to fit within this limit.
- Higher UART baud rates should improve throughput on the UART-like interface.
- Native USB throughput should be less dependent on the nominal baud parameter.
- Larger packets should reduce relative packet overhead and improve maximum throughput.
- Lower-bandwidth audio representations should be easier to transmit in real time.
- Feature return should require substantially less bandwidth than raw audio, although processing speed may limit how many features are actually returned.

### Method
1. Calculated theoretical audio bandwidths for different sample rates and formats.
2. Measured maximum throughput with speed=0, feat=False and store=none on /dev/ttyACM0 at 115200, 921600 and 2000000 baud.
3. Repeated maximum-throughput tests on /dev/ttyACM1 at the same nominal baud settings.
4. Tested real-time transmission with speed=1 for 16 kHz Int16 on /dev/ttyACM0 at 115200, 921600 and 2000000 baud.
5. Tested packet sizes of 8, 64, 320 and 1024 samples per packet at 2 Mbps using speed=0.
6. Tested real-time feasibility for 16 kHz Float32, Int16 and Int8 and 8 kHz Int16 and Int8 at 2 Mbps.
7. Enabled board-side feature computation for a one-second 16 kHz Int16 stream using 40 mel bands, a 480-sample window and 320-sample hop.

### Observations

#### A. Theoretical raw audio bandwidth
| Configuration | Raw bandwidth |
|---|---:|
| 16 kHz Float32 | 64,000 B/s |
| 16 kHz Int16 | 32,000 B/s |
| 16 kHz Int8 | 16,000 B/s |
| 8 kHz Float32 | 32,000 B/s |
| 8 kHz Int16 | 16,000 B/s |
| 8 kHz Int8 | 8,000 B/s |

Ideal UART payload ceilings assuming 10 bits per transmitted byte:
| Baud | Ideal capacity |
|---|---:|
| 115200 | 11,520 B/s |
| 921600 | 92,160 B/s |
| 2,000,000 | 200,000 B/s |

#### B. Maximum throughput  -  /dev/ttyACM0

![Maximum throughput on ACM0](../../plots/mission1/mission1_port_throughput.png)

| Baud | Transfer time | Throughput |
|---|---:|---:|
| 115200 | 2.820628 s | ~11,345 B/s |
| 921600 | 0.356008 s | ~89,886 B/s |
| 2,000,000 | 0.168493 s | ~189,920 B/s |

#### C. Maximum throughput  -  /dev/ttyACM1
| Nominal baud | Transfer time | Throughput |
|---|---:|---:|
| 115200 | 0.080141 s | ~399,296 B/s |
| 921600 | 0.078050 s | ~410,000 B/s |
| 2,000,000 | 0.080660 s | ~396,700 B/s |

#### D. Real-time 16 kHz Int16 on /dev/ttyACM0
| Baud | Send time | Audio duration | Result |
|---|---:|---:|---|
| 115200 | 2.842103 s | 1.0 s | Not real-time |
| 921600 | 1.007317 s | 1.0 s | Approximately real-time |
| 2,000,000 | 1.002026 s | 1.0 s | Approximately real-time |

All three tests reported 16,000 received samples, zero CRC errors, zero sequence gaps and zero UART errors.

#### E. Packet-size experiment

![Packet-size throughput](../../plots/mission1/mission1_packet_throughput.png)

The experiment used 32,000 bytes of 16 kHz Int16 audio, 2 Mbps, speed=0 and feat=False.

| Samples per packet | Frames OK | Transfer time | Throughput |
|---:|---:|---:|---:|
| 8 | 2001 | 0.365939 s | ~87,445 B/s |
| 64 | 251 | 0.115021 s | ~278,211 B/s |
| 320 | 51 | 0.072490 s | ~441,443 B/s |
| 1024 | 17 | 0.059159 s | ~540,923 B/s |

Port attribution limitation: The original packet-size sweep script and terminal log were not preserved, so the port used for this sweep could not be independently verified. The measured throughput values are retained as recorded. Values exceeding the conventional UART throughput ceiling suggest that the sweep may have used the native USB interface, but this cannot be conclusively established from the available artifacts.

All packet-size tests successfully received 16,000 samples with no CRC errors, sequence gaps or UART errors.

#### F. Real-time feasibility matrix

![Audio bandwidth comparison](../../plots/mission1/mission1_audio_bandwidth.png)

Tests used /dev/ttyACM0 at 2 Mbps, speed=1, feat=False and store=none.

| Sample rate | Format | Bytes sent | Send time | Result |
|---|---|---:|---:|---|
| 16 kHz | Float32 | 64,000 | 1.002743 s | Real-time |
| 16 kHz | Int16 | 32,000 | 1.001643 s | Real-time |
| 16 kHz | Int8 | 16,000 | 1.001381 s | Real-time |
| 8 kHz | Int16 | 16,000 | 1.001890 s | Real-time |
| 8 kHz | Int8 | 8,000 | 1.001218 s | Real-time |

#### Additional verified matrix  -  ACM1 (native USB)

A separate matrix was verified on `/dev/ttyACM1` at 2 Mbps, using speed=1, feat=False and store=none.

| Sample rate | Format | Bytes sent | Send time | Board time | Result |
|---|---|---:|---:|---:|---|
| 16 kHz | Float32 | 64,000 | 1.0031 s | 986 ms | Real-time |
| 16 kHz | Int16 | 32,000 | 1.0017 s | 983 ms | Real-time |
| 16 kHz | Int8 | 16,000 | 1.0013 s | 981 ms | Real-time |
| 8 kHz | Int16 | 16,000 | 1.0016 s | 963 ms | Real-time |
| 8 kHz | Int8 | 8,000 | 1.0013 s | 961 ms | Real-time |

All five tests reported zero CRC errors, length errors, sequence gaps, duplicate frames and UART errors.

#### G. Feature-return experiment
Settings: 16 kHz Int16, 40 mel bands, 480-sample window, 320-sample hop, speed=1, feat=True.

| Metric | Result |
|---|---:|
| Expected feature frames | 49 |
| Returned feature frames | 6 |
| Lost feature frames | 43 |
| CRC errors on return | 0 |
| Feature shape | 6 x 40 |
| Feature dtype | float32 |
| Feature bytes per frame | 160 bytes |
| Nominal feature payload bandwidth | ~8,000 B/s |
| Estimated wire bandwidth (including framing) | ~9,050 B/s |
| Audio send time | 1.002070 s |

Returned features were all -100 for the silence input. The measured compute_us values were approximately 1.85 million microseconds for the subsequent frames and lag_s increased progressively. The board did not keep up with the real-time feature-processing workload.

### Analysis
The `/dev/ttyACM0` throughput measurements scaled with the nominal baud rate and closely approached the ideal UART payload ceiling at higher baud settings. The `/dev/ttyACM1` measurements remained around 400 KB/s across the nominal baud settings, indicating that this interface behaved differently from a conventional baud-limited UART link.

The 16 kHz Int16 stream could not be delivered in real time at 115200 baud because its raw bandwidth requirement of 32,000 B/s exceeded the ideal UART capacity of 11,520 B/s. At 921600 and 2 Mbps, the stream was delivered approximately in real time.

Maximum throughput increased as packet size increased. Larger packets reduced the number of transmitted frames and the relative overhead associated with framing and CRC. However, the port used for the packet-size sweep could not be independently verified because the original script and terminal log were not preserved.

All five tested audio configurations were transmitted in real time at 2 Mbps on both tested interfaces in their respective real-time matrices. The raw audio bandwidth requirements of these configurations were compatible with the measured transmission performance.

The theoretical feature payload bandwidth was approximately 8 KB/s for 40 float32 bands at a nominal 50 frames per second. Including the estimated packet framing and overhead, the wire bandwidth was approximately 9,050 B/s. However, the board returned only 6 of the 49 expected feature frames. The absence of CRC errors indicates that the observed problem was not detected packet corruption. The increasing processing lag and low returned-frame count indicate that the current board-side feature implementation could not keep pace with the real-time workload. This processing limitation will be investigated and optimized in Mission 3.

### What we learnt
- Audio representation and sampling rate directly affect bandwidth requirements.
- Nominal baud rate matters on the UART-like interface, while the native USB interface behaved differently.
- Packet size has a significant effect on maximum throughput.
- 2 Mbps was sufficient for all five tested audio configurations in the real-time raw-stream experiment.
- Feature payload bandwidth can be relatively small, but computation may become the actual bottleneck.
- CRC errors and sequence gaps are useful indicators of communication integrity, but they do not measure processing speed.
- Mission 3 subsequently optimized feature extraction and measured its computational cost.

### LLM log

**Initial question:** How many bytes per second can I send to an ESP32-S3 over USB?

**LLM response summary:** The achievable data rate depends on the interface being used, the transmission protocol, packet overhead, and the board's processing workload. A conventional UART connection is constrained by its baud rate, while the native USB interface may behave differently. Theoretical bandwidth alone is insufficient to establish actual throughput, so measurements should be performed at different baud rates, packet sizes and data formats.

**How the response influenced the experiment:** This led to testing both serial interfaces, comparing throughput at multiple nominal baud rates, varying packet sizes, and measuring real-time transmission for different sample rates and formats. Feature-return performance was also tested separately to distinguish transmission limitations from onboard processing limitations.
# Mission 2  -  The Doorbell's Ears

## 1. Aim

The aim of Mission 2 was to investigate audio representation, quantisation, aliasing, recording memory limits, and persistent storage on the ESP32-S3. The mission also involved recording the team's complete set of audio clips, saving the recording to flash, and verifying its integrity after a power cycle.

The experiments covered:

- Quantisation and packing of audio samples into Int16 and Int8 formats.
- Investigating aliasing during downsampling from 48 kHz to 8 kHz.
- Comparing audio quality using Signal-to-Quantisation-Noise Ratio (SQNR).
- Measuring internal SRAM recording capacity.
- Investigating external PSRAM recording capacity.
- Implementing recording storage using LittleFS.
- Streaming and saving the complete Team 5 audio dataset.
- Verifying flash data using CRC and full data retrieval after power loss.

## 2. Background

Digital audio represents a continuous audio signal as discrete samples taken at a fixed sampling frequency. The sampling rate determines how many samples are recorded per second, while the quantisation format determines how each sample is represented digitally.

Higher bit-depth formats generally provide greater quantisation precision but require more memory. Int16 audio uses two bytes per sample, while Int8 audio uses one byte per sample. This makes Int8 more memory-efficient, although it can introduce greater quantisation noise.

When downsampling audio, frequency components above the new Nyquist frequency can fold into lower frequencies. This phenomenon is known as aliasing. An antialias filter attenuates high-frequency components before downsampling to reduce this effect.

The ESP32-S3 provides internal SRAM and external PSRAM for temporary recording storage. Internal SRAM is limited and is shared with the firmware and other runtime allocations. PSRAM provides substantially more recording capacity.

Flash memory provides non-volatile storage. Unlike SRAM and PSRAM, flash retains its contents when power is removed. LittleFS is a filesystem that allows the firmware to store and retrieve recordings from the flash partition.

The ESP32-S3 DevKitC-1 N16R8 variant used in this experiment has 16 MB of flash memory and 8 MB of PSRAM. The N16R8 designation indicates the flash and PSRAM capacities. OPI (Octal Peripheral Interface) PSRAM was enabled through the Arduino IDE Tools settings so that the board could access its external PSRAM. This allowed us to buffer recordings significantly larger than those that could fit in internal SRAM. Internal SRAM and PSRAM are volatile, whereas LittleFS stored in flash provides persistent storage across power cycles.

## 3. Prediction

Before conducting the experiments, the following outcomes were expected:

- Int16 quantisation would provide higher SQNR than Int8 quantisation.
- Downsampling from 48 kHz to 8 kHz without filtering would produce aliasing.
- Antialias filtering would suppress frequencies that would otherwise fold into the lower-frequency spectrum.
- Internal SRAM would support shorter recordings than PSRAM.
- PSRAM would support recordings substantially longer than internal SRAM.
- Flash storage would allow the complete dataset to survive power loss.
- Streaming at a controlled real-time rate would provide more reliable transmission than sending the entire payload as fast as possible.

## 4. Method

### 4.1 Quantisation and packing

Audio samples were represented using different digital formats, including Int16 and Int8. Offline experiments were conducted to compare quantisation performance at different scales.

The SQNR was measured for word audio and silence audio using different quantisation configurations.

### 4.2 Aliasing experiment

The offline audio study compared:

- A 48 kHz reference signal.
- An 8 kHz signal without antialias filtering.
- An 8 kHz signal with antialias filtering enabled.

The frequency spectra were examined to identify dominant spectral peaks and investigate the effect of filtering during downsampling.

### 4.3 SRAM recording capacity

The ESP32-S3 was configured to receive audio samples and store them in internal SRAM.

The recording sizes were progressively increased to investigate the maximum successfully tested allocation. The recording was transferred over USB serial using the board communication protocol.

The experiments were conducted using the ESP32-S3 DevKitC-1 N16R8 with PSRAM enabled in the Arduino configuration, while the SRAM storage path was explicitly selected for the recording allocation.

### 4.4 PSRAM recording capacity

The recording storage path was changed to PSRAM. Larger payloads were transmitted at a controlled real-time speed to investigate the recording capacity and reliability.

The tests included 1 MB, 5 MB and 8 MB recording allocations.

### 4.5 Flash storage implementation

The firmware's SAVE functionality was implemented using LittleFS.

The recording buffer was written to `/rec.bin` in flash using chunks. The implementation checked write lengths and calculated a CRC for the saved recording.

A flash CRC operation was implemented to read the saved recording and calculate its CRC independently.

### 4.6 Full dataset streaming and persistence verification

The Team 5 dataset was generated using `team_audio.py`.

The 144 clips were converted into 16 kHz Int16 audio with antialias filtering enabled. The clips were concatenated into one payload.

The payload was streamed to the ESP32-S3 using USB serial at a controlled real-time speed. The recording was stored in PSRAM and subsequently saved to flash using the SAVE command.

The recording was verified using CRC checks. The ESP32-S3 was then unplugged, left without power, and reconnected. After reboot, the flash recording was retrieved using the DUMP command and compared byte-for-byte with the reconstructed original dataset on the laptop.

## 5. Observations

### 5.1 Aliasing and antialias filtering

![Aliasing spectra](../../plots/mission2/m2_alias_spectra.png)


The offline spectral experiment produced the following dominant spectral observations:

| Sampling condition | Dominant observed peak |
|---|---:|
| 48 kHz reference | 7,200 Hz |
| 8 kHz without filtering | 800 Hz |
| 8 kHz with antialias filtering | 50 Hz |

The 7,200 Hz component folded into the 800 Hz region during 8 kHz sampling without filtering.

The alias frequency was:

\[
f_{\text{alias}}=|7200-8000|=800\text{ Hz}
\]

The 800 Hz peak was observed in the unfiltered 8 kHz spectrum. After antialias filtering, the 800 Hz peak was no longer the dominant spectral component.

The filtered spectrum had a dominant remaining peak at 50 Hz.

These observations were obtained from the offline analysis.

The spectral analysis plots are available in `plots/mission2/m2_alias_spectra.png`, showing the 48 kHz reference, the unfiltered 8 kHz result and the filtered 8 kHz result. The SQNR comparison plot is available in `plots/mission2/m2_sqnr.png`, visualising the measured quantisation noise across the tested formats and scales. These plots complement the CSV measurements in `results/mission2/m2_alias_peaks.csv` and `results/mission2/m2_sqnr.csv`.

### 5.2 SQNR measurements

![SQNR measurements](../../plots/mission2/m2_sqnr.png)


The offline quantisation study produced the following mean SQNR measurements:

| Clip type | Format | Scale | Mean SQNR (dB) | Minimum SQNR (dB) |
|---|---|---:|---:|---:|
| Word | Int16 | 1.0 | 77.64 | 73.23 |
| Word | Int8 | 1.0 | 29.40 | 25.03 |
| Word | Int8 | 0.75 | 31.90 | 27.50 |
| Word | Int8 | 0.5 | 29.65 | 22.48 |
| Word | Int8 | 0.25 | 12.79 | 8.55 |
| Word | Int8 | Peak-based | 34.40 | 30.79 |
| Silence | Int16 | 1.0 | 68.12 | 68.08 |
| Silence | Int8 | 1.0 | 19.90 | 19.86 |
| Silence | Int8 | 0.75 | 22.40 | 22.37 |
| Silence | Int8 | 0.5 | 25.90 | 25.86 |
| Silence | Int8 | 0.25 | 31.92 | 31.88 |
| Silence | Int8 | Peak-based | 45.94 | 45.03 |

The measurements showed that Int16 had higher SQNR than the tested Int8 configurations.

Among the fixed Int8 scales tested, scale 0.75 produced the highest mean SQNR for word audio. For silence audio, scale 0.25 produced higher SQNR than the other fixed scales tested.

Peak-based scaling produced the highest reported SQNR for both word and silence audio in the offline study.

### 5.3 Internal SRAM recording capacity

Internal SRAM recording tests produced the following observations:

| Recording size | Result |
|---|---|
| 64,000 bytes allocation request | Successful |
| 128,000 bytes allocation request | Successful at controlled real-time speed |
| 150,000 bytes | Successful |
| 155,000 bytes | Successful |
| 156,000 bytes | Successful |
| 157,000 bytes | Successful |
| 158,000 bytes | Successful |
| 159,000 bytes | Successful |
| 159,500 bytes | Successful |
| 159,700 bytes | Successful |
| 160,000 bytes | Allocation failure |

A 159,700-byte recording allocation was successfully tested. An allocation request of 160,000 bytes failed because the largest available contiguous internal heap block was 159,732 bytes at the time of the test.

Therefore, 159,700 bytes was the maximum successfully tested allocation in this experiment. This is an experimentally observed limit under the tested firmware and memory conditions, not a universal SRAM capacity.

The 128,000-byte test initially failed during an as-fast-as-possible transmission but succeeded when transferred at a controlled real-time speed.

### 5.4 PSRAM recording capacity

PSRAM recording tests produced the following results:

| Recording size | Duration at 16 kHz Int16 | Result |
|---|---:|---|
| 1 MB | 31.25 seconds | Successful |
| 5 MB | 156.25 seconds | Successful |
| 8 MB | 250 seconds | Successful |

All three tests completed without detected transmission errors.

The 8 MB recording was the largest successfully tested PSRAM allocation in these experiments. The exact physical maximum was not determined.

### 5.5 Full 144-clip dataset streaming

The Team 5 dataset was streamed to the ESP32-S3 using 16 kHz Int16 audio.

| Parameter | Result |
|---|---:|
| Number of clips | 144 |
| Sample rate | 16 kHz |
| Format | Int16 |
| Payload size | 4,608,000 bytes |
| Total samples | 2,304,000 |
| Recording duration | Approximately 144 seconds |
| Frames received | 7,201 |
| CRC errors | 0 |
| Length errors | 0 |
| Sequence gaps | 0 |
| Duplicate packets | 0 |
| UART errors | 0 |
| Storage overflow | 0 |

The stream completed successfully.

The PSRAM CRC was:

`b6167c08`

### 5.6 Flash SAVE

The full PSRAM recording was saved to LittleFS flash.

| Parameter | Result |
|---|---:|
| Recording size saved | 4,608,000 bytes |
| SAVE duration reported | 12.332 seconds |
| PSRAM CRC | `b6167c08` |
| Flash CRC after SAVE | `b6167c08` |

The CRC obtained from the saved flash recording matched the PSRAM CRC.

### 5.7 Power-cycle and full dump verification

After saving the recording, the ESP32-S3 was disconnected from USB power for approximately 10 seconds and reconnected without reflashing the firmware.

The flash CRC was checked after reboot.

The recording was then retrieved from flash using the DUMP command and compared with the reconstructed original dataset on the laptop.

| Verification | Result |
|---|---|
| Original payload size | 4,608,000 bytes |
| Dumped flash size | 4,608,000 bytes |
| Original CRC32 | `b6167c08` |
| Dump CRC32 | `b6167c08` |
| Byte-for-byte comparison | True |
| Power-cycle persistence | Verified |

The complete recording was retrieved successfully after power loss. The dumped byte sequence matched the original payload exactly.

## 6. Analysis

The aliasing experiment demonstrated that frequencies above the Nyquist frequency of the target sampling rate can fold into lower frequencies during downsampling. The observed 7,200 Hz component folded into the 800 Hz region when sampled at 8 kHz without filtering.

The antialias-filtered experiment showed suppression of this component. This demonstrates the importance of filtering before downsampling audio.

The quantisation study showed that Int16 provided substantially higher SQNR than the tested Int8 configurations. Although Int8 reduces storage requirements, its performance depended on the scale and signal type. The scale that produced better SQNR for silence was not the best fixed scale for word audio.

Internal SRAM provided limited recording capacity. The largest successful allocation tested was 159,700 bytes, while the 160,000-byte allocation failed under the tested conditions.

PSRAM allowed substantially larger recordings. An 8 MB recording was successfully received, demonstrating the practical usefulness of external PSRAM for storing audio on the ESP32-S3.

The full Team 5 dataset required 4,608,000 bytes. This was larger than the experimentally tested SRAM recording capacity, making PSRAM necessary for the complete recording under our tested conditions.

LittleFS provided persistent storage for the dataset. The recording was saved to flash, verified using CRC, and successfully retrieved after power loss.

The byte-for-byte comparison after reboot provided stronger verification than a CRC-only check because the entire retrieved payload was compared directly against the reconstructed original dataset.

Based on the tested requirements, the selected recording configuration was 16 kHz Int16 audio with antialias filtering enabled, stored temporarily in PSRAM and saved to flash for persistent storage.

The recording stored in PSRAM did not survive the power cycle because PSRAM is volatile memory. After unplugging and reconnecting the board, the PSRAM buffer was empty and the board reported no active recording in memory. However, the recording saved to LittleFS in flash remained intact. After reboot, we dumped the entire 4,608,000-byte recording from flash and compared it byte-for-byte with the original transmitted payload. The dump matched exactly, and both CRC values were b6167c08. This confirms that the recording persisted in flash even though the volatile PSRAM copy was lost.

## 7. What we learnt

- Audio sampling rate and quantisation format directly affect storage requirements.
- Downsampling without antialias filtering can introduce spectral aliasing.
- Antialias filtering reduces unwanted spectral components before downsampling.
- Int16 provided substantially higher SQNR than the tested Int8 configurations.
- Int8 performance depends on the quantisation scale and the type of signal.
- Internal SRAM is limited and must be considered when allocating recording buffers.
- PSRAM allows significantly larger audio recordings.
- Transmission speed affects reliability; controlled real-time transmission was successful in tests where burst transmission had failed.
- LittleFS can be used to store recordings persistently on the ESP32-S3.
- CRC verification helps detect recording corruption.
- Full data retrieval and byte-for-byte comparison after a power cycle verifies persistent recording integrity.

## 8. LLM log

The LLM was used as a technical assistant during the mission to:

- Explain audio quantisation, aliasing and SQNR.
- Help plan and interpret recording-capacity experiments.
- Assist with debugging transmission failures and distinguishing transport failures from allocation limits.
- Guide the implementation and verification of the flash SAVE and DUMP procedures.
- Assist in organizing experimental evidence and interpreting results.

All hardware measurements were obtained from experiments conducted on the ESP32-S3. Offline audio analysis results were distinguished from physical-board measurements. Results were checked against the recorded terminal outputs, CSV evidence and CRC verification.

The final configuration and conclusions were selected based on the experimentally observed results rather than assumptions.
# Mission 3 Record: Features on the Board

**Team 5 (Edgy)** | AI255TBD Edge AI, Module 2 ("The Doorbell's Ears")
**Role Rotation (Mission 3):** Builder: **Arya Habbu** | Measurer: Bhavanish | Skeptic: Kanishk | Scribe: Anushka

> **Status:** All offline NumPy, C++ compilation, accuracy verification (`<= 0.05 dB` across all 144 Team 5 clips), bandwidth math, and protocol-simulation tests are **complete and verified**. Physical ESP32-S3 hardware measurements are marked `[PENDING BOARD RUN]` and will be populated directly from `python -m experiments.mission3.m3_compute board` during the Friday/Saturday board slots.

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
   - Run the live hardware suite via `python -m experiments.mission3.m3_compute board --port <USB_PORT> --com-port <COM_PORT>`.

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
- `plots/mission3/mission3_numpy_logmel_classes.png`
- `plots/mission3/mission3_cpp_vs_numpy_diff.png`
- `plots/mission3/mission3_speedup_and_bandwidth.png`

### B. ESP32-S3 Board Measurements (Friday & Saturday Board Slots)

![C++ versus NumPy feature differences](../../plots/mission3/mission3_cpp_vs_numpy_diff.png)

![Log-mel feature classes](../../plots/mission3/mission3_numpy_logmel_classes.png)

![Feature extraction speedup and bandwidth](../../plots/mission3/mission3_speedup_and_bandwidth.png)


> `[PENDING BOARD RUN]`  -  Run `python -m experiments.mission3.m3_compute board --port <USB_PORT> --com-port <COM_PORT> --phase starter` (Friday) and `--phase fast` (Saturday) and paste the generated table from `results/mission3/m3_board_*.csv`:

| Run | Port | Config | `feat` | `speed` | `avg_us` | `max_us` | `lag_s` (end) | `lost_features` | Max \|board - NumPy\| (dB) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Starter 10 s | USB | `baseline_mel40` | True | 1.0 | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | n/a |
| Starter 10 s | COM | `baseline_mel40` | True | 1.0 | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | n/a |
| Fast 10 s check | USB | `baseline_mel40` | True | 1.0 | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING <= 0.05]` |
| Speed sweep | USB | `baseline_mel40` | False | max zero-loss | 0 | 0 | `[PENDING]` | 0 | n/a |
| Speed sweep | USB | `baseline_mel40` | True | max zero-loss | `[PENDING]` | `[PENDING]` | `[PENDING]` | 0 | n/a |
| `25 ms / 10 ms` | USB | `hop10ms_mel40` | True | 1.0 | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING <= 0.05]` |
| `13 MFCCs` | USB | `mfcc13` | True | 1.0 | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING <= 0.05]` |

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

## 7. What We Learnt

1. Never evaluate trigonometric functions (`cosf`/`sinf`) inside real-time DSP inner loops when twiddle factors depend only on fixed `nfft`.
2. Sparse representation of triangular mel filterbanks eliminates >96% of multiply-adds with zero accuracy loss.
3. Comparing board output against NumPy **on the exact same quantised samples (`xhat`)** cleanly isolates arithmetic error (`< 0.0002 dB` here) from quantisation error (Mission 5).

## 8. LLM Log

See [docs/methodology/llm_log_mission3.md](../methodology/llm_log_mission3.md) for the pre-Mission 3 ESP32-S3 512-point FFT timing estimate and optimization discussion log.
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
| `compute_us` avg / max |  -  | 570 / 616 us | 35x inside the 20,000 us budget |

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
# Mission 5 Record: Laptop vs Board (Domain Shift)

**Team 5 (Edgy)** | AI255TBD Edge AI, Module 2 ("The Doorbell's Ears")
**Role Rotation (Mission 5):** Builder: **Anushka Phookan** | Measurer: Arya | Skeptic (cross-check): Bhavanish | Scribe: Kanishk  
**Board runs and analysis:** 28 Nov 2026, ESP32-S3 on the native USB port, sketch commit `d1f247a` with the fast `features.h`.
**Raw data:** `results/mission5/m5_board_<setting>.npz` (board frames), `results/mission5/m5_summary.csv`, `results/mission5/m5_per_band.csv`, `results/mission5/m5_per_class.csv`, `results/mission5/m5_classifier.csv`, `results/mission5/m5_classifier_50splits.csv`, `plots/mission5/m5_diff_heatmaps.png`. Code: `experiments/mission5/m5_shift.py`, `classifier.py`, `tests/test_mission5.py`.

---

## 1. Aim

Measure how different the board's features are from a laptop's, find where the difference comes from (the audio the board receives, or the board's arithmetic), repeat this for int8 at two scales and for 8 kHz without the anti-alias filter, test whether the difference changes what a simple classifier decides, and choose the setting to ship.

---

## 2. Background

- **Laptop features:** `features_np.py` on the **original float32 clips** (16 kHz, filter on). For the 8 kHz setting the laptop reference is 8 kHz clips **with** the filter on, as the README asks.
- **Board features:** the board receives quantised samples, rebuilds `x = q × S / (2^(b−1) − 1)` and runs the fast `features.h` (Mission 3).
- **Two causes of difference:**
  - *input part* = NumPy on the **same quantised samples the board received** − laptop. This is quantisation, plus, for the 8 kHz setting, the missing filter.
  - *arithmetic part* = board − NumPy on the same quantised samples. This is the board's float32 maths against NumPy's float64.
  - total = board − laptop = input part + arithmetic part.
- **Classifier (README recipe, `classifier.py`):** one vector per clip = mean and standard deviation of each of the 40 bands (80 numbers); standardise each dimension with the training set's mean and spread; nearest centroid (Euclidean). Trained on **laptop** features of two thirds of the clips (16 per class, 96 clips), tested on the other third (8 per class, 48 clips) with laptop features and then with board features. Split seed 5, stratified. With 48 test clips one clip is 2.1 percentage points, so we also repeated the split 50 times.

---

## 3. Prediction

From the README clues, Mission 2's results, and a rehearsal in which we ran every setting through the sketch's own code compiled on the laptop (before using the board):

1. **int16, S = 1:** almost no difference. Quantisation noise at 16 bits is far below the speech (Mission 2: SQNR 77.6 dB on words), and the board matched NumPy within 0.000061 dB in Mission 4.
2. **int8, S = 1:** quantisation noise is about 256 times larger (48 dB higher). It sets a floor under the quietest bands, so board values there will be **higher** than the laptop's, and `_silence` (the quietest class) will differ most.
3. **int8, smaller S:** a smaller S lowers the noise floor, but samples louder than S clip. The loudest Team 5 clip peaks at 0.701, so S = 0.75 should not clip and S = 0.5 should clip loud words.
4. **8 kHz without the filter:** Mission 2 (`docs/missions/mission2_record.md` §5.1) found a 7,200 Hz component that folds to 8,000 − 7,200 = **800 Hz** at 8 kHz. The board's 8 kHz features should show a large difference in the mel bands around 800 Hz.
5. **Arithmetic part:** below 0.001 dB everywhere (the rehearsal gave at most 0.00012 dB).

---

## 4. Method

1. `python -m experiments.mission5.m5_shift board --port /dev/cu.usbmodem101`: streams all 144 clips once per setting at `speed = 1`, features on, `store = "none"`, 320 samples per packet, and saves every returned frame.

   | Setting | fs | Filter on board audio | Format | S | win / hop / nfft | Audio bytes/s |
   |---|---:|---|---|---:|---|---:|
   | `i16_S1` | 16,000 | on | int16 | 1.0 | 480 / 320 / 512 | 32,000 |
   | `i8_S1` | 16,000 | on | int8 | 1.0 | 480 / 320 / 512 | 16,000 |
   | `i8_S0.75` | 16,000 | on | int8 | 0.75 | 480 / 320 / 512 | 16,000 |
   | `i8_S0.5` | 16,000 | on | int8 | 0.5 | 480 / 320 / 512 | 16,000 |
   | `8k_nofilter_i16` | 8,000 | **off** | int16 | 1.0 | 240 / 160 / 256 | 16,000 |

   All settings use 30 ms windows, 20 ms hops and 40 mel bands (the 8 kHz framing is the `fs8k_mel40` entry in `settings.py`). S = 0.75 is the best fixed int8 scale for words in Mission 2 (`docs/missions/mission2_record.md` §5.2).
2. `python -m experiments.mission5.m5_shift analyse`: keeps the 49 frames that lie wholly inside each clip (7,056 frames per setting), computes laptop, NumPy-on-quantised and board features for the same frames, and reports mean and worst |difference| overall, per band and per class, a class × band heat map, and the classifier.

---

## 5. Observations

### A. Every board run was loss-free

| Setting | Packets sent | `frames_ok` | `seq_gaps` | `bad_crc` | `bad_crc_back` | Features | avg compute |
|---|---:|---:|---:|---:|---:|---:|---:|
| `i16_S1` | 7,200 | 7,201 | 0 | 0 | 0 | 7,199 / 7,199 | 570 us |
| `i8_S1` | 7,200 | 7,201 | 0 | 0 | 0 | 7,199 / 7,199 | 570 us |
| `i8_S0.75` | 7,200 | 7,201 | 0 | 0 | 0 | 7,199 / 7,199 | 570 us |
| `i8_S0.5` | 7,200 | 7,201 | 0 | 0 | 0 | 7,199 / 7,199 | 570 us |
| `8k_nofilter_i16` | 3,600 | 3,601 | 0 | 0 | 0 | 7,199 / 7,199 | 297 us |

(`frames_ok` includes the END frame, see Mission 4.)

### B. Board against laptop, 7,056 frames per setting (`results/mission5/m5_summary.csv`)

| Setting | Mean \|board − laptop\| | Worst | Signed mean (board − laptop) | Input part: mean / worst | Arithmetic part: worst |
|---|---:|---:|---:|---:|---:|
| `i16_S1` | **0.0056 dB** | 0.12 dB | +0.000 dB | 0.0056 / 0.12 dB | 0.000061 dB |
| `i8_S1` | 1.62 dB | 17.0 dB | +1.27 dB | 1.62 / 17.0 dB | 0.000042 dB |
| `i8_S0.75` | 1.16 dB | 14.2 dB | +0.77 dB | 1.16 / 14.2 dB | 0.000076 dB |
| `i8_S0.5` | 0.81 dB | 26.4 dB | +0.42 dB | 0.81 / 26.4 dB | 0.000053 dB |
| `8k_nofilter_i16` | 8.37 dB | 55.4 dB | +8.22 dB | 8.37 / 55.4 dB | 0.000328 dB |

### C. Per class: mean \|board − laptop\| in dB (`results/mission5/m5_per_class.csv`)

| Setting | on | off | stop | go | _unknown | _silence |
|---|---:|---:|---:|---:|---:|---:|
| `i16_S1` | 0.0053 | 0.0057 | 0.0053 | 0.0052 | 0.0048 | 0.0072 |
| `i8_S1` | 1.57 | 1.65 | 1.52 | 1.53 | 1.41 | **2.05** |
| `i8_S0.75` | 1.12 | 1.19 | 1.09 | 1.08 | 1.02 | **1.47** |
| `i8_S0.5` | 0.84 | 0.84 | 0.78 | 0.81 | 0.67 | **0.95** |
| `8k_nofilter_i16` | 7.88 | 8.30 | 8.36 | 7.82 | 7.66 | **10.20** |

Worst \|board − laptop\| per class, in dB:

| Setting | on | off | stop | go | _unknown | _silence |
|---|---:|---:|---:|---:|---:|---:|
| `i16_S1` | 0.08 | 0.10 | 0.10 | 0.12 | 0.10 | 0.12 |
| `i8_S1` | 17.0 | 14.6 | 17.0 | 14.7 | 15.6 | 16.5 |
| `i8_S0.75` | 14.2 | 13.9 | 13.2 | 13.7 | 12.1 | 13.2 |
| `i8_S0.5` | 26.4 | 23.9 | 22.8 | 22.9 | 18.0 | 11.1 |
| `8k_nofilter_i16` | 54.6 | 53.3 | 53.8 | 55.4 | 54.6 | 55.0 |

### D. Per band (`results/mission5/m5_per_band.csv`, `plots/mission5/m5_diff_heatmaps.png`)

![Per-band laptop versus board difference heatmaps](../../plots/mission5/m5_diff_heatmaps.png)


The mean and worst difference for each of the 40 bands in every setting are in `results/mission5/m5_per_band.csv`; the class × band means are drawn in `plots/mission5/m5_diff_heatmaps.png`.


- **int8:** the largest mean differences are in the low mel bands 2–6 (about 110–470 Hz; e.g. `i8_S1` band 3: 2.12 dB) and in `_silence` (heat maps). For `i8_S0.5`, bands 20–22 (about 1.7–2.4 kHz) join the top six. The worst single values are in band 2 (`i8_S1`, 17.0 dB), band 10 (`i8_S0.75`, 14.2 dB) and band 21 (`i8_S0.5`, 26.4 dB).
- **Edge bands 0–1 (20–164 Hz) and 38–39 (6.5–8 kHz)** change little under int8 (mean 0.03–0.33 dB). On the laptop these bands are loud on average (bands 0, 1, 38, 39: −25, −35, −16, −18 dB, against about −43 dB for bands 2 and 37), and bands 38–39 contain the 7,200 Hz component found in Mission 2.
- **8 kHz without the filter:** bands 14, 15 and 16 differ most (mean 27.8, 35.6 and 29.2 dB). Band 15 is centred on **797 Hz**; 8,000 − 7,200 = 800 Hz. Band 39 (top of the 8 kHz range) is next at 21.0 dB.

### E. Clipping (samples where `round(x / S × 127)` falls outside −128…127 and is clipped)

| Setting | Clipped samples | Clips affected |
|---|---:|---|
| `i8_S1`, `i8_S0.75`, `i16_S1`, 8 kHz | 0 | none |
| `i8_S0.5` | 2,169 of 2,304,000 | 69 of 144 (on 14, off 16, stop 14, go 15, _unknown 10, _silence 0) |

For `i8_S0.5`, 314 of the 7,056 compared frames contain a clipped sample. In those frames the mean \|board − laptop\| in bands 19–22 (about 1.6–2.4 kHz) is 5.00 dB, against 0.86 dB in frames without clipping (all bands: 1.78 vs 0.77 dB). The single worst difference (26.4 dB, clip 2, frame 15, band 21) is in a clipped frame.

### F. Classifier trained on laptop features (`results/mission5/m5_classifier.csv`, `results/mission5/m5_classifier_50splits.csv`)

| Setting | Test accuracy, laptop features (seed 5) | Test accuracy, board features (seed 5) | 50 splits: laptop | 50 splits: board | 50 splits: board − laptop (min, max) |
|---|---:|---:|---:|---:|---:|
| `i16_S1` | 85.4% (41/48) | **85.4% (41/48)** | 79.8% ± 5.0 | 79.8% ± 5.0 | **0.0** (0.0, 0.0) |
| `i8_S1` | 85.4% | 68.8% (33/48) | 79.8% ± 5.0 | 71.4% ± 4.2 | −8.3 (−20.8, +2.1) |
| `i8_S0.75` | 85.4% | 81.3% (39/48) | 79.8% ± 5.0 | 79.9% ± 4.4 | +0.1 (−10.4, +6.2) |
| `i8_S0.5` | 85.4% | 87.5% (42/48) | 79.8% ± 5.0 | 77.1% ± 5.2 | −2.7 (−8.3, +4.2) |
| `8k_nofilter_i16` (trained on filtered 8 kHz laptop features) | 62.5% | 33.3% (16/48) | 63.2% ± 5.5 | 24.2% ± 5.6 | −39.0 (−54.2, −22.9) |

Chance is 16.7% (6 classes).

---

## 6. Analysis

**The board's arithmetic is not the problem.** In every setting the arithmetic part is at most 0.00033 dB, more than 150 times below the 0.05 dB limit. Almost all of the board-against-laptop difference comes from the audio the board was given.

**int16 at S = 1 is effectively the laptop.** Mean difference 0.0056 dB, worst 0.12 dB. On all 50 splits the board's int16 features gave exactly the same accuracy as the laptop's. For this setting the domain shift does not matter.

**int8 raises the quiet bands.** The signed mean is positive (+1.27 dB at S = 1): board values are higher, as the README clue predicts. Quantisation noise adds energy, and it matters most where the signal is weakest, which is why `_silence`, the quietest class (average level −33.0 dB against −23.1 to −24.9 dB for the word classes), differs most (2.05 dB against 1.41–1.65 dB for words) and why the loud edge bands hardly change. At S = 1 this costs the classifier 8.3 points on average over 50 splits.

**A smaller S trades noise for clipping.** S = 0.75 lowers the noise floor (mean 1.16 dB against 1.62 dB) without clipping a single sample, and its average accuracy over 50 splits equals the laptop's (79.9% vs 79.8%). S = 0.5 lowers the mean further (0.81 dB) but clips samples in 69 clips, all of them words. Clipping explains its largest errors: frames with a clipped sample differ by 5.00 dB on average in bands 19–22 (about 1.6–2.4 kHz) against 0.86 dB in frames without, and the single worst difference (26.4 dB) is in a clipped frame; `_silence`, with no clipped samples, has the smallest worst case (11.1 dB). This is what the README clue says ("clipping moves the loudest"). It costs 2.7 points on average. Its seed-5 result (87.5%, above the laptop) is within the split-to-split spread of ±5 points, so we do not read it as an improvement.

**Removing the filter is the most damaging change.** Without the anti-alias filter, the 7,200 Hz component folds to 800 Hz and appears as a large false peak in band 15 (centred on 797 Hz), in every class. Once sampled, it cannot be removed because it looks like real 800 Hz sound. A classifier trained on properly filtered audio drops from 63.2% to 24.2% on average, close to chance. This confirms Mission 2's reasoning: the filter must come before sampling.

**Choice to ship: 16 kHz, filter on, int16, S = 1.**
- Board features match the laptop to 0.0056 dB on average, and classification is unchanged.
- The cost is bandwidth and storage, which we have room for: 32,000 B/s of audio against a measured loss-free limit of 5x real time on USB and 2.82x on COM at 921,600 baud (Mission 4), and 4,608,000 bytes for all 144 clips against `fs_total = 9,830,400` bytes of flash.
- If bandwidth or storage had to be halved, int8 with S = 0.75 is the next choice (average accuracy equal to the laptop's, no clipping on our clips), but it depends on knowing the loudest input in advance; S too small clips, S too large raises the noise floor.

---

## 7. What We Learnt

- Separate the causes before blaming the board: comparing the board with NumPy on the same quantised samples showed the board's arithmetic contributes at most 0.00033 dB; the rest came from what we chose to send.
- int8 is not "half as good": it adds a noise floor that hurts quiet sounds most, and its scale S must be chosen between noise (S too large) and clipping (S too small).
- An anti-alias filter that is missing cannot be fixed afterwards: the alias at 800 Hz reduced accuracy to near chance.
- One train/test split of 48 clips is too small to rank settings that are within a few points; repeating the split 50 times showed which differences are real.

---

## 8. LLM Log

| Date | Prompt / Question | Summary of LLM Answer | How We Verified / Used It |
|---|---|---|---|
| 2026-11-28 | How should the laptop-against-board difference be split into causes, and how should the README's nearest-centroid classifier be built? | Compare board with NumPy on the same quantised samples (arithmetic) and NumPy-on-quantised with laptop (input); classifier on per-clip mean and standard deviation per band, standardised with training statistics. | Arithmetic part ≤ 0.00033 dB on the board (`results/mission5/m5_summary.csv`); classifier tested in `tests/test_mission5.py`; board int16 accuracy identical to laptop on all 50 splits (`results/mission5/m5_classifier_50splits.csv`). |
| 2026-11-28 | Why does the 8 kHz unfiltered setting differ most around band 15? | The 7,200 Hz component folds to 8,000 − 7,200 = 800 Hz without the filter. | Band 15 is centred on 797 Hz and has the largest mean difference, 35.6 dB (`results/mission5/m5_per_band.csv`). |
# Team 5 ("Edgy")  -  LLM Log & Team Reflection

## 1. Role Rotation Matrix (Missions 1–5)

Each member holds every role (`Builder`, `Measurer`, `Skeptic`, `Scribe`) at least once across the five missions:

| Mission | Builder | Measurer | Skeptic | Scribe |
|---|---|---|---|---|
| **1. The pipe** | Kanishk | Anushka | Arya | Bhavanish |
| **2. What to send, where to keep it** | Bhavanish | Kanishk | Anushka | Arya |
| **3. Features on the board** | Arya | Bhavanish | Kanishk | Anushka |
| **4. Nothing lost** | Anushka | Arya | Bhavanish | Kanishk |
| **5. Laptop vs board** | Anushka | Arya | Bhavanish | Kanishk |

---

## 2. Consolidated LLM Log

The LLM was used as a technical assistant for understanding concepts, planning experiments,
debugging implementations, interpreting measurements and improving documentation.
The summaries below describe documented use and experimental verification; they are not
verbatim transcripts of every interaction.

### Mission 1  -  Communication and Data Transfer

- **Documented initial question:** How many bytes per second can I send to an ESP32-S3 over USB?
- **Answer summary:** Throughput depends on the interface, baud rate, packet overhead and board workload. Theoretical bandwidth alone is insufficient, so different interfaces, baud rates, packet sizes and data formats should be measured.
- **How it was used:** This informed the comparison of both serial interfaces, throughput measurements at different nominal baud rates, packet-size tests and real-time audio transmission experiments.
- **Verification:** Board measurements were recorded in the Mission 1 report and supporting CSV files. Both interfaces and multiple audio configurations were experimentally evaluated. Feature-return measurements also identified onboard computation as a bottleneck.

### Mission 2  -  Sampling, Quantisation and Storage

- **LLM assistance summary:** Assistance was used to understand quantisation, SQNR, aliasing, antialias filtering, memory allocation and persistent storage; plan experiments; troubleshoot transmission and storage issues; and interpret results.
- **How it was used:** The work included quantisation and aliasing analysis, SRAM and PSRAM capacity experiments, LittleFS SAVE/DUMP implementation and integrity verification.
- **Verification:** Offline measurements, board experiments, CRC checks and a byte-for-byte comparison after a power cycle were used to verify the results. The complete recording was successfully recovered from flash after power loss.

### Mission 3  -  Embedded Feature Computation

See [docs/methodology/llm_log_mission3.md](../methodology/llm_log_mission3.md) for the detailed log, including the FFT performance question, optimization approach and verification against the NumPy reference.

### Mission 4  -  Data Loss and Label Alignment

See [docs/missions/mission4_report.md §8](../missions/mission4_report.md#8-llm-log) for the documented LLM assistance and verification of packet-loss accounting, label alignment and processing performance.

### Mission 5  -  Dataset Shift and Classification

See [docs/missions/mission5_record.md §8](../missions/mission5_record.md#8-llm-log) for the documented LLM assistance and verification of board-versus-laptop feature comparison, classification, quantisation and aliasing analysis.

---

## 3. Team Reflection

1. **What worked well in our role rotation and hand-offs:**

   Having different mission objectives allowed the team to work through communication,
   storage, feature computation, data-loss handling and classification as connected stages.
   The results and code from earlier missions provided a foundation for later experiments.

2. **Where predictions differed most from board measurements (and what the Skeptic caught):**

   The feature-computation workload initially could not keep up with real-time audio
   processing. Optimization in Mission 3 substantially improved processing performance.
   Mission 4 also highlighted the importance of accounting for missing packets when
   aligning frames and labels, rather than assuming that transmitted data always produces
   correctly aligned features.

3. **What slowed us down (Tools settings, ports, buffer limits) and how we fixed it:**

   Identifying the two serial interfaces, dealing with memory allocation limits, configuring
   board storage and separating communication problems from processing limitations took
   additional experimentation. We addressed these through interface comparisons, controlled
   transmission tests, memory-capacity experiments and repeated verification.

4. **How we used LLMs safely (and any time the board proved an LLM claim wrong):**

   LLMs were used for technical explanations, experiment planning, debugging assistance
   and interpreting results. Their suggestions were treated as guidance rather than
   measurements. Board tests, code tests, recorded outputs, CRC checks and numerical
   comparisons were used to validate the conclusions. Experimental results were preferred
   over unverified assumptions.
