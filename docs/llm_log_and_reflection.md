# Team 5 ("Edgy") — LLM Log & Team Reflection

## 1. Role Rotation Matrix (Missions 1–5)

Each member holds every role (`Builder`, `Measurer`, `Skeptic`, `Scribe`) at least once across the five missions:

| Mission | Builder | Measurer | Skeptic | Scribe |
|---|---|---|---|---|
| **1. The pipe** | Kanishk | Anushka | Arya | Bhavanish |
| **2. What to send, where to keep it** | Bhavanish | Kanishk | Anushka | Arya |
| **3. Features on the board** | Arya | Bhavanish | Kanishk | Anushka |
| **4. Nothing lost** | Anushka | Arya | Bhavanish | Kanishk |
| **5. Laptop vs board** | Bhavanish | Anushka | Arya | Kanishk |

---

## 2. Consolidated LLM Log

*(Per README §6: record every LLM prompt, summary of its answer, and how we verified it on the board or in code.)*

### Pre-Mission 1 (Required)
- **Prompt:** *"How many bytes per second can I send to an ESP32-S3 over USB?"*
- **Owner:** Kanishk
- **LLM Answer:** `[FILL FROM KANISHK]`
- **Board / Empirical Check:** `[FILL FROM MISSION 1]`

### Mission 1 & Mission 2
| Mission | Member | Prompt / Question | LLM Answer Summary | Verification / Outcome |
|---|---|---|---|---|
| Mission 1 | `[Name]` | `[Prompt]` | `[Answer]` | `[Verified on board]` |
| Mission 2 | `[Name]` | `[Prompt]` | `[Answer]` | `[Verified on board]` |

### Pre-Mission 3 & Mission 3 (Required)
- See detailed log in [docs/llm_log_mission3.md](llm_log_mission3.md) (includes the required *"How long does a 512-point FFT take on an ESP32-S3?"* prompt and optimization verification: `4,697.09 us` starter vs `13.15 us` fast on laptop, `<= 0.000080 dB` vs NumPy).

### Mission 4 & Mission 5
| Mission | Member | Prompt / Question | LLM Answer Summary | Verification / Outcome |
|---|---|---|---|---|
| Mission 4 | Anushka | See [docs/mission4_report.md §8](mission4_report.md#8-llm-log) | Explanations of the `first_sample` shift and its fix, the `frames_ok` count and the COM speed cap | Verified on the board: shift `0`, `lost_features = 5`, `zero_loss = True`, COM 2.82x, USB 5x (`results/m4_board_20261128_221459.csv`, `results/m4_effective_speed_20261128_2220.csv`) |
| Mission 5 | Anushka | See [docs/mission5_record.md §8](mission5_record.md#8-llm-log) | Splitting the board-vs-laptop difference into input and arithmetic parts, building the nearest-centroid classifier, and the 800 Hz alias | Verified on the board: arithmetic part ≤ `0.00033 dB`, int16 accuracy identical to laptop on all 50 splits, band 15 (797 Hz) largest 8 kHz difference (`results/m5_summary.csv`, `results/m5_classifier_50splits.csv`, `results/m5_per_band.csv`) |

---

## 3. Team Reflection

1. **What worked well in our role rotation and hand-offs:**  
   `[FILL ON SUNDAY EVENING]`
2. **Where predictions differed most from board measurements (and what the Skeptic caught):**  
   `[FILL ON SUNDAY EVENING]`
3. **What slowed us down (Tools settings, ports, buffer limits) and how we fixed it:**  
   `[FILL ON SUNDAY EVENING]`
4. **How we used LLMs safely (and any time the board proved an LLM claim wrong):**  
   `[FILL ON SUNDAY EVENING]`
