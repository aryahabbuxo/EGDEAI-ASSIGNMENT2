# Team 5 ("Edgy") — Definition of Done Checklist

> **Rule (Roadmap p. 11):** Tick each item `[x]` only when **someone other than its owner** has checked it.  
> **Submission:** Zip `team_05_module2/` and submit by **Monday, 30 November 2026**.

---

## A. Hand-in Items
- [ ] **PDF** with mission records for Missions 1 to 5, each under all 8 headings (`Aim`, `Background`, `Prediction`, `Method`, `Observations`, `Analysis`, `What we learnt`, `LLM log`) — *Checked by:* `____`
- [ ] **All Python code** (`.py` or `.ipynb`), verified running from a clean folder next to `team_audio.py` and `speech_pool.npz` (`settings.py`, `quantise.py`, `m1_pipe.py`, `m2_alias.py`, `features_np.py`, `m3_compute.py`, `m4_loss.py`, `label.py`, `m5_shift.py`, `classifier.py`) — *Checked by:* `____`
- [ ] **Finished sketch** (`doorbell_board_starter/doorbell_board_starter.ino` + `features.h`) and exact **Arduino Tools settings** recorded — *Checked by:* `____`
- [ ] **Dataset** (`team05_dataset.npz` with `features`, `label`, `clip_id`, `first_sample` per frame) — *Checked by:* `____`
- [ ] **Data card** (`data_card.md` and/or inside PDF) — *Checked by:* `____`
- [ ] **One-page commitment memo** (inside PDF, `docs/commitment_memo.md`) — *Checked by:* `____`
- [ ] **LLM log & team reflection** (inside PDF, `docs/llm_log_and_reflection.md`, including role rotation table) — *Checked by:* `____`

## B. Commitment Memo Completeness
- [ ] Sampling rate, filter, format, scale, and how the doorbell chooses scale before hearing anything — *Checked by:* `____`
- [ ] Port, speed, and margin over real time — *Checked by:* `____`
- [ ] Where the recording lives, its size, exact Tools settings, and room left — *Checked by:* `____`
- [ ] Feature settings, compute time against `20 ms` budget, and bytes/s sent back (`9,050 B/s`) — *Checked by:* `____`
- [ ] What was lost and how we know — *Checked by:* `____`
- [ ] Laptop-against-board difference and whether it matters — *Checked by:* `____`
- [ ] The one thing most likely to break our design — *Checked by:* `____`

## C. Live Run & Viva Drill (Rehearse Sunday Evening)
- [ ] Stream all 144 clips with the memo's settings, `SAVE` to flash, unplug & replug, `dump("flash")`, and match CRC — *Checked by:* `____`
- [ ] Show loss counts (`packets_sent`, `frames_ok`, `seq_gaps`, `bad_crc`, `lost_features`) and `team05_dataset.npz` — *Checked by:* `____`
- [ ] **Viva drill (all 4 members, no laptop):** each member can explain how the design changes when one number changes (`8 kHz` vs `16 kHz`, `int8` vs `int16`, `hop 10 ms` vs `20 ms`, `COM` at `115,200` baud) — *Checked by:* `____`
