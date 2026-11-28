# Mission 1 — The Doorbell's Ears
## Team 5 — Edge AI Module 2

### Aim
Investigate audio streaming bandwidth, communication throughput, packet overhead, real-time transmission feasibility and feature-return bandwidth between a laptop and the ESP32-S3 board.

### Background
Audio bandwidth depends on sampling rate and representation. At 16 kHz, Float32 uses 4 bytes per sample, Int16 uses 2 bytes per sample and Int8 uses 1 byte per sample. UART transmission requires additional framing bits, so its practical capacity is lower than its nominal baud rate. Packet headers and CRC add further communication overhead.

The experiment used an ESP32-S3 DevKitC-1 N16R8. Two serial interfaces were observed: /dev/ttyACM0 (USB Single Serial) and /dev/ttyACM1 (USB JTAG/serial interface). The board reported a CPU frequency of 240 MHz and 16 MB flash.

### Prediction
- Raw audio bandwidth should increase proportionally with sample rate and bytes per sample.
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

#### B. Maximum throughput — /dev/ttyACM0
| Baud | Transfer time | Throughput |
|---|---:|---:|
| 115200 | 2.820628 s | ~11,345 B/s |
| 921600 | 0.356008 s | ~89,886 B/s |
| 2,000,000 | 0.168493 s | ~189,920 B/s |

#### C. Maximum throughput — /dev/ttyACM1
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
The experiment used 32,000 bytes of 16 kHz Int16 audio, 2 Mbps, speed=0 and feat=False.

| Samples per packet | Frames OK | Transfer time | Throughput |
|---:|---:|---:|---:|
| 8 | 2001 | 0.365939 s | ~87,445 B/s |
| 64 | 251 | 0.115021 s | ~278,211 B/s |
| 320 | 51 | 0.072490 s | ~441,443 B/s |
| 1024 | 17 | 0.059159 s | ~540,923 B/s |

All packet-size tests successfully received 16,000 samples with no CRC errors, sequence gaps or UART errors.

#### F. Real-time feasibility matrix
Tests used /dev/ttyACM0 at 2 Mbps, speed=1, feat=False and store=none.

| Sample rate | Format | Bytes sent | Send time | Result |
|---|---|---:|---:|---|
| 16 kHz | Float32 | 64,000 | 1.002743 s | Real-time |
| 16 kHz | Int16 | 32,000 | 1.001643 s | Real-time |
| 16 kHz | Int8 | 16,000 | 1.001381 s | Real-time |
| 8 kHz | Int16 | 16,000 | 1.001890 s | Real-time |
| 8 kHz | Int8 | 8,000 | 1.001218 s | Real-time |

All tests reported no CRC errors, sequence gaps, duplicate frames or UART errors.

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
| Audio send time | 1.002070 s |

Returned features were all -100 for the silence input. The measured compute_us values were approximately 1.85 million microseconds for the subsequent frames and lag_s increased progressively. The board did not keep up with the real-time feature-processing workload.

### Analysis
The /dev/ttyACM0 throughput measurements scaled with nominal baud rate and closely approached the ideal UART payload ceiling at higher baud settings. The /dev/ttyACM1 measurements remained around 400 KB/s across the nominal baud settings, indicating that this interface behaved differently from a conventional baud-limited UART link.

The 16 kHz Int16 stream could not be delivered in real time at 115200 baud because its raw bandwidth requirement of 32,000 B/s exceeded the ideal UART capacity of 11,520 B/s. At 921600 and 2 Mbps, the stream was delivered approximately in real time.

Maximum throughput increased as packet size increased. Larger packets reduced the number of transmitted frames and the relative overhead associated with framing and CRC.

All five tested audio configurations were transmitted in real time at 2 Mbps. The raw audio bandwidth requirement of each configuration was below the ideal capacity of the link.

The theoretical feature payload bandwidth was approximately 8 KB/s for 40 float32 bands at 50 nominal frames per second. However, the board returned only 6 of 49 expected feature frames. The absence of CRC errors indicates that the observed problem was not detected packet corruption. The increasing processing lag and low returned-frame count indicate that the current board-side feature implementation could not keep pace with the real-time workload. This is a processing limitation that will be investigated and optimized in Mission 3.

### What we learnt
- Audio representation and sampling rate directly affect bandwidth requirements.
- Nominal baud rate matters on the UART-like interface, while the native USB interface behaved differently.
- Packet size has a significant effect on maximum throughput.
- 2 Mbps was sufficient for all five tested audio configurations in the real-time raw-stream experiment.
- Feature payload bandwidth can be relatively small, but computation may become the actual bottleneck.
- CRC errors and sequence gaps are useful indicators of communication integrity, but they do not measure processing speed.
- Mission 3 will focus on optimizing feature extraction and measuring its computational cost.

### LLM log
AI assistance was used to help structure experiment scripts, explain bandwidth calculations, organize measured results into tables, generate plotting scripts and interpret the measurements. Experimental values in this record were taken from the team's actual terminal outputs. AI assistance did not replace the physical experiments.
