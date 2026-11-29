# Mission 1 — The Doorbell's Ears
## Team 5 — Edge AI Module 2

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

Port attribution limitation: The original packet-size sweep script and terminal log were not preserved, so the port used for this sweep could not be independently verified. The measured throughput values are retained as recorded. Values exceeding the conventional UART throughput ceiling suggest that the sweep may have used the native USB interface, but this cannot be conclusively established from the available artifacts.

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

#### Additional verified matrix — ACM1 (native USB)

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
- Mission 3 will focus on optimizing feature extraction and measuring its computational cost.

### LLM log

**Initial question:** How many bytes per second can I send to an ESP32-S3 over USB?

**LLM response summary:** The achievable data rate depends on the interface being used, the transmission protocol, packet overhead, and the board's processing workload. A conventional UART connection is constrained by its baud rate, while the native USB interface may behave differently. Theoretical bandwidth alone is insufficient to establish actual throughput, so measurements should be performed at different baud rates, packet sizes and data formats.

**How the response influenced the experiment:** This led to testing both serial interfaces, comparing throughput at multiple nominal baud rates, varying packet sizes, and measuring real-time transmission for different sample rates and formats. Feature-return performance was also tested separately to distinguish transmission limitations from onboard processing limitations.
