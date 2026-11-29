"""
m2_study.py -- Mission 2 offline study (no board needed): aliasing spectra + SQNR.

    python -m experiments.mission2.m2_study    # writes plots/mission2/m2_*.png and results/mission2/m2_*.csv, prints a summary
"""
from __future__ import annotations
import csv, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import settings as cfg
from quantise import quantise, sqnr_db
from team_audio import clip_list, get_clip

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_PLOTS_DIR = os.path.join(_REPO_ROOT, "plots", "mission2")
_RESULTS_DIR = os.path.join(_REPO_ROOT, "results", "mission2")
os.makedirs(_PLOTS_DIR, exist_ok=True); os.makedirs(_RESULTS_DIR, exist_ok=True)
TEAM = cfg.TEAM
clips = clip_list(TEAM)
sil_ids = [i for i, l in clips if l == "_silence"]
word_ids = [i for i, l in clips if l in ("on", "off", "stop", "go")]


def spectrum_db(x, fs):
    w = np.hanning(len(x))
    X = np.fft.rfft(x * w)
    p = (np.abs(X) ** 2) / np.sum(w ** 2)
    return np.fft.rfftfreq(len(x), 1 / fs), 10 * np.log10(np.maximum(p, 1e-20))


def top_peaks(f, db, n=4, min_sep=40.0):
    order = np.argsort(db)[::-1]; out = []
    for i in order:
        if f[i] < 20: continue
        if all(abs(f[i] - g) > min_sep for g, _ in out):
            out.append((float(f[i]), float(db[i])))
        if len(out) == n: break
    return out


def alias(f, fs):  # distance from nearest whole multiple of fs
    return abs(f - fs * round(f / fs))


# ---------- 1. aliasing on a silence clip ----------
sid = sil_ids[0]
x48 = get_clip(TEAM, sid, fs=48000, antialias=False)
x8_raw = get_clip(TEAM, sid, fs=8000, antialias=False)
x8_aa = get_clip(TEAM, sid, fs=8000, antialias=True)
panels = [("48 kHz (reference)", 48000, x48), ("8 kHz, NO filter", 8000, x8_raw), ("8 kHz, antialias=True", 8000, x8_aa)]
fig, ax = plt.subplots(1, 3, figsize=(15, 4), sharey=True)
peak_rows = []
for a, (t, fs, x) in zip(ax, panels):
    f, db = spectrum_db(x, fs)
    a.plot(f / 1000, db, lw=0.7); a.set_title(t); a.set_xlabel("kHz"); a.grid(alpha=.3)
    for pf, pd in top_peaks(f, db):
        peak_rows.append((t, round(pf, 1), round(pd, 1)))
ax[0].set_ylabel("dB")
plt.tight_layout(); plt.savefig(os.path.join(_PLOTS_DIR, "m2_alias_spectra.png"), dpi=130); plt.close()

with open(os.path.join(_RESULTS_DIR, "m2_alias_peaks.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["panel", "peak_hz", "level_db"]); w.writerows(peak_rows)

peaks48 = [r for r in peak_rows if r[0].startswith("48")]
peaks8 = [r for r in peak_rows if r[0].startswith("8 kHz, NO")]
peaks8aa = [r for r in peak_rows if "antialias" in r[0]]
print("== Aliasing (silence clip id %d) ==" % sid)
print("48 kHz peaks (Hz, dB):", [(p, d) for _, p, d in peaks48])
print("8 kHz no filter     :", [(p, d) for _, p, d in peaks8])
print("8 kHz antialias     :", [(p, d) for _, p, d in peaks8aa])
whine = [p for _, p, d in peaks48 if 5000 < p < 8000]
for wf in whine:
    print(f"  true {wf:.0f} Hz -> alias at fs=8000: {alias(wf, 8000):.0f} Hz")

# ---------- 2. SQNR ----------
def peak(x): return float(np.max(np.abs(x)))

rows = []
def run(label, ids, fs, aa):
    for fmt, scales in (("i16", [1.0]), ("i8", [1.0, 0.75, 0.5, 0.25, "peak"])):
        for S in scales:
            vals = []
            for i in ids[:12]:
                x = get_clip(TEAM, i, fs=fs, antialias=aa)
                s = peak(x) * 1.0001 if S == "peak" else S
                s = max(s, 1e-9)
                _, xh = quantise(x, fmt, s)
                vals.append(sqnr_db(x, xh))
            fin = [v for v in vals if np.isfinite(v)]
            clipped = None
            rows.append([label, fs, fmt, S, round(float(np.mean(fin)), 2), round(float(np.min(fin)), 2)])

run("word", word_ids, 16000, True)
run("silence", sil_ids, 16000, True)
# peak levels, to explain the scale choice
wp = np.mean([peak(get_clip(TEAM, i, 16000, True)) for i in word_ids[:12]])
sp = np.mean([peak(get_clip(TEAM, i, 16000, True)) for i in sil_ids[:12]])

with open(os.path.join(_RESULTS_DIR, "m2_sqnr.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["clip_type", "fs", "fmt", "scale", "sqnr_db_mean", "sqnr_db_min"]); w.writerows(rows)
print("\n== SQNR (mean over 12 clips, 16 kHz, antialias) ==")
print(f"{'clip':8}{'fmt':5}{'S':>7}{'mean dB':>10}{'min dB':>9}")
for r in rows:
    print(f"{r[0]:8}{r[2]:5}{str(r[3]):>7}{r[4]:>10}{r[5]:>9}")
print(f"\nmean peak |x|: words={wp:.3f}  silence={sp:.4f}")

fig, a = plt.subplots(figsize=(7, 4))
lab = [f"{r[0]}\n{r[2]} S={r[3]}" for r in rows]
a.bar(range(len(rows)), [r[4] for r in rows], color=["#4c72b0" if r[2] == "i16" else "#dd8452" for r in rows])
a.set_xticks(range(len(rows))); a.set_xticklabels(lab, fontsize=6, rotation=60); a.set_ylabel("SQNR (dB)")
a.set_title("SQNR by format / scale"); a.grid(axis="y", alpha=.3)
plt.tight_layout(); plt.savefig(os.path.join(_PLOTS_DIR, "m2_sqnr.png"), dpi=130); plt.close()

# ---------- 3. data rate for the candidate configs ----------
print("\n== Bytes/s on the wire (320-sample packets, 13 B overhead) ==")
for fs in (16000, 8000):
    for fmt, b in (("f32", 4), ("i16", 2), ("i8", 1)):
        bps = fs * b * (1 + 13 / (320 * b))
        print(f"fs={fs:5} {fmt}: {bps:8.0f} B/s   1 s stored = {fs*b:6d} B   144 clips = {144*fs*b/1e6:5.2f} MB")
