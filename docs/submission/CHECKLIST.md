# Team 5 ("Edgy") — Definition of Done Checklist

> **Rule (Roadmap p. 11):** Tick each item `[x]` only when **someone other than its owner** has checked it.  
> **Submission:** Zip `team_05_module2/` and submit by **Monday, 30 November 2026**.

---

## A. Hand-in Items
- [ ] **PDF** (`docs/submission/submission_report.pdf`, compiled from `docs/submission/submission_report.md`) with mission records for Missions 1 to 5 (`docs/missions/mission1_record.md`, `docs/missions/mission2_record.md`, `docs/missions/mission3_report.md`, `docs/missions/mission4_report.md`, `docs/missions/mission5_record.md`), each under all 8 headings (`Aim`, `Background`, `Prediction`, `Method`, `Observations`, `Analysis`, `What we learnt`, `LLM log`) — *Checked by:* `____`
- [ ] **All Python code & tests**, verified running from the repository root alongside `team_audio.py` and `data/speech_pool.npz` (`pytest -v` using `tests/test_mission3.py`, `tests/test_mission4.py`, `tests/test_mission5.py`; root modules `settings.py`, `board_link.py`, `quantise.py`, `features_np.py`, `label.py`, `classifier.py`; tools `tools/sim_board.py`, `tools/bench_features.cpp`; and mission scripts under `experiments/mission1/` through `experiments/mission5/` via module invocation such as `python -m experiments.mission2.m2_study`, `python -m experiments.mission3.m3_compute verify`, `python -m experiments.mission4.m4_loss sim`, `python -m experiments.mission5.m5_shift analyse`) — *Checked by:* `____`
- [ ] **Finished sketch & reference firmware** (`firmware/doorbell_board_starter/doorbell_board_starter.ino`, `firmware/doorbell_board_starter/features.h`, `firmware/doorbell_board_starter/partitions.csv`; starter baselines in `reference/doorbell_board_starter_orig.ino`, `reference/features_starter.h`) and exact **Arduino Tools settings** recorded — *Checked by:* `____`
- [ ] **Dataset** (`data/team05_dataset.npz` with `features`, `label`, `clip_id`, `first_sample` per frame, generated from `data/speech_pool.npz`) — *Checked by:* `____`
- [ ] **Data card** (`data_card.md` and/or inside `docs/submission/submission_report.pdf`) — *Checked by:* `____`
- [ ] **One-page commitment memo** (inside `docs/submission/submission_report.pdf`, source in `docs/submission/commitment_memo.md`) — *Checked by:* `____`
- [ ] **LLM log & team reflection** (inside `docs/submission/submission_report.pdf`, source in `docs/methodology/llm_log_and_reflection.md` and `docs/methodology/llm_log_mission3.md`, including role rotation table) — *Checked by:* `____`
- [ ] **Experimental evidence (CSVs & plots)** archived by mission under `results/mission1/`, `results/mission2/`, `results/mission3/`, `results/mission4/`, `results/mission5/` and `plots/mission1/`, `plots/mission2/`, `plots/mission3/`, `plots/mission5/` (Mission 4 outputs are CSVs in `results/mission4/`) — *Checked by:* `____`

## B. Commitment Memo Completeness (`docs/submission/commitment_memo.md`)
- [ ] Sampling rate, filter, format, scale, and how the doorbell chooses scale before hearing anything — *Checked by:* `____`
- [ ] Port, speed, and margin over real time — *Checked by:* `____`
- [ ] Where the recording lives, its size, exact Tools settings, and room left — *Checked by:* `____`
- [ ] Feature settings, compute time against `20 ms` budget, and bytes/s sent back (`9,050 B/s`) — *Checked by:* `____`
- [ ] What was lost and how we know — *Checked by:* `____`
- [ ] Laptop-against-board difference and whether it matters — *Checked by:* `____`
- [ ] The one thing most likely to break our design — *Checked by:* `____`

## C. Live Run & Viva Drill (Rehearse Sunday Evening)
- [ ] Stream all 144 clips with the memo's settings (`python -m experiments.mission2.m2_board --port <PORT> full` / `python -m experiments.mission2.mission2_flash_dataset`), `SAVE` to flash, unplug & replug, `dump("flash")`, and match CRC — *Checked by:* `____`
- [ ] Show loss counts (`packets_sent`, `frames_ok`, `seq_gaps`, `bad_crc`, `lost_features`) via `python -m experiments.mission4.m4_loss` and inspect `data/team05_dataset.npz` (`python label.py`) — *Checked by:* `____`
- [ ] **Viva drill (all 4 members, no laptop):** each member can explain how the design changes when one number changes (`8 kHz` vs `16 kHz`, `int8` vs `int16`, `hop 10 ms` vs `20 ms`, `COM` at `115,200` baud) — *Checked by:* `____`
