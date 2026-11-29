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
