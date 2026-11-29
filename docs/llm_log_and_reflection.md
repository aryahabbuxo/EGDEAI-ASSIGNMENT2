# Team 5 ("Edgy") — LLM Log & Team Reflection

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

### Mission 1 — Communication and Data Transfer

- **Documented initial question:** How many bytes per second can I send to an ESP32-S3 over USB?
- **Answer summary:** Throughput depends on the interface, baud rate, packet overhead and board workload. Theoretical bandwidth alone is insufficient, so different interfaces, baud rates, packet sizes and data formats should be measured.
- **How it was used:** This informed the comparison of both serial interfaces, throughput measurements at different nominal baud rates, packet-size tests and real-time audio transmission experiments.
- **Verification:** Board measurements were recorded in the Mission 1 report and supporting CSV files. Both interfaces and multiple audio configurations were experimentally evaluated. Feature-return measurements also identified onboard computation as a bottleneck.

### Mission 2 — Sampling, Quantisation and Storage

- **LLM assistance summary:** Assistance was used to understand quantisation, SQNR, aliasing, antialias filtering, memory allocation and persistent storage; plan experiments; troubleshoot transmission and storage issues; and interpret results.
- **How it was used:** The work included quantisation and aliasing analysis, SRAM and PSRAM capacity experiments, LittleFS SAVE/DUMP implementation and integrity verification.
- **Verification:** Offline measurements, board experiments, CRC checks and a byte-for-byte comparison after a power cycle were used to verify the results. The complete recording was successfully recovered from flash after power loss.

### Mission 3 — Embedded Feature Computation

See [docs/llm_log_mission3.md](llm_log_mission3.md) for the detailed log, including the FFT performance question, optimization approach and verification against the NumPy reference.

### Mission 4 — Data Loss and Label Alignment

See [docs/mission4_report.md §8](mission4_report.md#8-llm-log) for the documented LLM assistance and verification of packet-loss accounting, label alignment and processing performance.

### Mission 5 — Dataset Shift and Classification

See [docs/mission5_record.md §8](mission5_record.md#8-llm-log) for the documented LLM assistance and verification of board-versus-laptop feature comparison, classification, quantisation and aliasing analysis.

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
