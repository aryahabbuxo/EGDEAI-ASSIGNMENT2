// features.h -- Fast ESP32-S3 / C++ feature pipeline (Module 2, Mission 3)
// Author: Arya Habbu (Team 5 - Edgy)
//
// Exact functional match to the handout recipe (and within < 0.05 dB of NumPy):
//   frame -> Hann (symmetric, numpy.hanning) -> zero-pad to nfft
//   -> bit-reversal + in-place radix-2 DIT FFT with precomputed twiddle tables
//   -> |FFT|^2 / nfft -> sparse HTK mel triangles (20 Hz .. fs/2)
//   -> 10*log10(max(m, 1e-10)) -> optional orthonormal DCT-II
//
// Pure C++, no Arduino calls, so it compiles identically on ESP32-S3 and laptop g++.
#pragma once
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

struct FeatCfg {
  int fs = 16000, win = 480, hop = 320, nfft = 512, mels = 40, mfcc = 0;
};

class FeaturePipeline {
 public:
  FeatCfg c;
  bool ok = false;

  bool begin(const FeatCfg &cfg) {
    end();
    c = cfg;
    if (c.nfft < 16 || c.nfft > 2048 || (c.nfft & (c.nfft - 1)) || c.win > c.nfft || c.win < 2 ||
        c.hop < 1 || c.mels < 1 || c.mels > 128 || c.mfcc < 0 || c.mfcc > c.mels) {
      return false;
    }

    nb = c.nfft / 2 + 1;
    inv_nfft = 1.0f / (float)c.nfft;
    log2n = 0;
    for (int t = c.nfft; t > 1; t >>= 1) log2n++;

    window = allocf(c.win);
    re = allocf(c.nfft);
    im = allocf(c.nfft);
    pw = allocf(nb);
    melv = allocf(c.mels);
    tw_re = allocf(c.nfft / 2);
    tw_im = allocf(c.nfft / 2);
    bitrev = (int *)malloc(sizeof(int) * c.nfft);
    mel_start = (int *)malloc(sizeof(int) * c.mels);
    mel_len = (int *)malloc(sizeof(int) * c.mels);
    mel_off = (int *)malloc(sizeof(int) * c.mels);
    if (c.mfcc) dct = allocf((size_t)c.mfcc * c.mels);

    if (!window || !re || !im || !pw || !melv || !tw_re || !tw_im || !bitrev ||
        !mel_start || !mel_len || !mel_off || (c.mfcc && !dct)) {
      end();
      return false;
    }

    // 1. Precomputed symmetric Hann window (matches numpy.hanning(win))
    for (int n = 0; n < c.win; n++) {
      window[n] = (float)(0.5 - 0.5 * cos(2.0 * M_PI * n / (c.win - 1)));
    }

    // 2. Precomputed bit-reversal permutation and radix-2 twiddle tables
    for (int k = 0; k < c.nfft; k++) {
      int r = 0;
      for (int b = 0; b < log2n; b++) r = (r << 1) | ((k >> b) & 1);
      bitrev[k] = r;
    }
    for (int j = 0; j < c.nfft / 2; j++) {
      double angle = -2.0 * M_PI * j / (double)c.nfft;
      tw_re[j] = (float)cos(angle);
      tw_im[j] = (float)sin(angle);
    }

    // 3. Precomputed sparse HTK mel filterbank (skips all zero triangle weights)
    auto hz2mel = [](double f) { return 2595.0 * log10(1.0 + f / 700.0); };
    auto mel2hz = [](double m) { return 700.0 * (pow(10.0, m / 2595.0) - 1.0); };
    double m0 = hz2mel(20.0), m1 = hz2mel(c.fs / 2.0);
    double *edge = (double *)malloc(sizeof(double) * (c.mels + 2));
    if (!edge) { end(); return false; }
    for (int i = 0; i < c.mels + 2; i++) edge[i] = mel2hz(m0 + (m1 - m0) * i / (c.mels + 1));

    int total_nnz = 0;
    for (int m = 0; m < c.mels; m++) {
      double lo = edge[m], hi = edge[m + 2];
      int first = -1, last = -1;
      for (int k = 0; k < nb; k++) {
        double f = (double)k * c.fs / c.nfft;
        if (f > lo && f < hi) {
          if (first < 0) first = k;
          last = k;
        }
      }
      mel_off[m] = total_nnz;
      if (first >= 0) {
        mel_start[m] = first;
        mel_len[m] = last - first + 1;
        total_nnz += mel_len[m];
      } else {
        mel_start[m] = 0;
        mel_len[m] = 0;
      }
    }

    mel_w = allocf(total_nnz > 0 ? (size_t)total_nnz : 1);
    if (!mel_w) { free(edge); end(); return false; }
    for (int m = 0; m < c.mels; m++) {
      double lo = edge[m], ce = edge[m + 1], hi = edge[m + 2];
      int start = mel_start[m], len = mel_len[m], off = mel_off[m];
      for (int i = 0; i < len; i++) {
        int k = start + i;
        double f = (double)k * c.fs / c.nfft;
        double w = (f <= ce) ? ((f - lo) / (ce - lo)) : ((hi - f) / (hi - ce));
        mel_w[off + i] = (float)w;
      }
    }
    free(edge);

    // 4. Precomputed orthonormal DCT-II matrix (when mfcc > 0)
    for (int q = 0; q < c.mfcc; q++) {
      double scale = (q == 0) ? sqrt(1.0 / c.mels) : sqrt(2.0 / c.mels);
      for (int m = 0; m < c.mels; m++) {
        dct[(size_t)q * c.mels + m] =
            (float)(scale * cos(M_PI * q * (2 * m + 1) / (2.0 * c.mels)));
      }
    }

    ok = true;
    return true;
  }

  int outSize() const { return c.mfcc ? c.mfcc : c.mels; }

  // frame: c.win float samples (already dequantised). out: outSize() floats.
  void compute(const float *frame, float *out) {
    // Window + zero-pad directly into bit-reversed order for in-place DIT FFT
    for (int n = 0; n < c.win; n++) {
      int r = bitrev[n];
      re[r] = frame[n] * window[n];
      im[r] = 0.0f;
    }
    for (int n = c.win; n < c.nfft; n++) {
      int r = bitrev[n];
      re[r] = 0.0f;
      im[r] = 0.0f;
    }

    fft();

    for (int k = 0; k < nb; k++) {
      float rk = re[k], ik = im[k];
      pw[k] = (rk * rk + ik * ik) * inv_nfft;
    }

    for (int m = 0; m < c.mels; m++) {
      const int len = mel_len[m];
      const float *w = mel_w + mel_off[m];
      const float *p = pw + mel_start[m];
      float s = 0.0f;
      for (int i = 0; i < len; i++) s += w[i] * p[i];
      melv[m] = 10.0f * log10f(s > 1e-10f ? s : 1e-10f);
    }

    if (!c.mfcc) {
      memcpy(out, melv, sizeof(float) * c.mels);
      return;
    }
    for (int q = 0; q < c.mfcc; q++) {
      const float *d = dct + (size_t)q * c.mels;
      float s = 0.0f;
      for (int m = 0; m < c.mels; m++) s += d[m] * melv[m];
      out[q] = s;
    }
  }

  void end() {
    float **fps[] = {&window, &re, &im, &pw, &mel_w, &melv, &dct, &tw_re, &tw_im};
    for (auto p : fps) { free(*p); *p = nullptr; }
    int **ips[] = {&bitrev, &mel_start, &mel_len, &mel_off};
    for (auto p : ips) { free(*p); *p = nullptr; }
    ok = false;
  }

  ~FeaturePipeline() { end(); }

 private:
  int nb = 0, log2n = 0;
  float inv_nfft = 0.0f;
  float *window = nullptr, *re = nullptr, *im = nullptr, *pw = nullptr;
  float *mel_w = nullptr, *melv = nullptr, *dct = nullptr;
  float *tw_re = nullptr, *tw_im = nullptr;
  int *bitrev = nullptr, *mel_start = nullptr, *mel_len = nullptr, *mel_off = nullptr;

  static float *allocf(size_t n) { return (float *)malloc(sizeof(float) * n); }

  // In-place radix-2 Cooley-Tukey decimation-in-time FFT (9 * 256 = 2,304 butterflies at nfft=512).
  void fft() {
    for (int s = 1; s <= log2n; s++) {
      const int half = 1 << (s - 1);
      const int step = half << 1;
      const int tw_stride = c.nfft >> s;
      for (int base = 0; base < c.nfft; base += step) {
        for (int j = 0; j < half; j++) {
          const int i0 = base + j;
          const int i1 = i0 + half;
          const int tw_idx = j * tw_stride;
          const float wr = tw_re[tw_idx];
          const float wi = tw_im[tw_idx];
          const float vr = re[i1];
          const float vi = im[i1];
          const float tr = wr * vr - wi * vi;
          const float ti = wr * vi + wi * vr;
          const float ur = re[i0];
          const float ui = im[i0];
          re[i0] = ur + tr;
          im[i0] = ui + ti;
          re[i1] = ur - tr;
          im[i1] = ui - ti;
        }
      }
    }
  }
};
