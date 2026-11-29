# Mission 2 — The Doorbell's Ears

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
