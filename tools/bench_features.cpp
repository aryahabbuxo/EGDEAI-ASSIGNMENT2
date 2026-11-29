// bench_features.cpp -- Laptop C++ harness for features.h (starter or fast).
// Reads raw float32 audio samples from stdin (or --in <path>), runs FeaturePipeline
// across whole frames (win, hop), times compute() accurately with steady_clock,
// and writes raw float32 features to --out <path> and JSON stats to stdout.
//
// Compile fast:    g++ -O2 -std=c++17 tools/bench_features.cpp -o tools/bench_fast
// Compile starter: g++ -O2 -std=c++17 -DUSE_STARTER_FEATURES tools/bench_features.cpp -o tools/bench_starter
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

#ifdef USE_STARTER_FEATURES
#include "../reference/features_starter.h"
#else
#include "../firmware/doorbell_board_starter/features.h"
#endif

static void usage() {
  std::fprintf(stderr,
               "Usage: bench_features --in <f32.bin> --out <feat.bin> "
               "[--fs 16000 --win 480 --hop 320 --nfft 512 --mels 40 --mfcc 0 --repeats 1 --clip-samples 0]\n");
}

int main(int argc, char **argv) {
  std::string in_path, out_path;
  FeatCfg cfg;
  int repeats = 1;
  size_t clip_samples = 0;

  for (int i = 1; i < argc; i++) {
    std::string a = argv[i];
    auto need = [&](const char *flag) -> const char * {
      if (i + 1 >= argc) {
        std::fprintf(stderr, "Missing value for %s\n", flag);
        std::exit(2);
      }
      return argv[++i];
    };
    if (a == "--in") in_path = need("--in");
    else if (a == "--out") out_path = need("--out");
    else if (a == "--fs") cfg.fs = std::atoi(need("--fs"));
    else if (a == "--win") cfg.win = std::atoi(need("--win"));
    else if (a == "--hop") cfg.hop = std::atoi(need("--hop"));
    else if (a == "--nfft") cfg.nfft = std::atoi(need("--nfft"));
    else if (a == "--mels") cfg.mels = std::atoi(need("--mels"));
    else if (a == "--mfcc") cfg.mfcc = std::atoi(need("--mfcc"));
    else if (a == "--repeats") repeats = std::atoi(need("--repeats"));
    else if (a == "--clip-samples") clip_samples = (size_t)std::strtoull(need("--clip-samples"), nullptr, 10);
    else {
      usage();
      return 2;
    }
  }
  if (in_path.empty() || out_path.empty() || repeats < 1) {
    usage();
    return 2;
  }

  std::FILE *fin = std::fopen(in_path.c_str(), "rb");
  if (!fin) {
    std::perror("fopen input");
    return 1;
  }
  std::fseek(fin, 0, SEEK_END);
  long bytes = std::ftell(fin);
  std::fseek(fin, 0, SEEK_SET);
  if (bytes < 0 || bytes % sizeof(float) != 0) {
    std::fprintf(stderr, "Invalid input byte size: %ld\n", bytes);
    std::fclose(fin);
    return 1;
  }
  size_t n_samples = (size_t)bytes / sizeof(float);
  std::vector<float> samples(n_samples);
  if (n_samples > 0 && std::fread(samples.data(), sizeof(float), n_samples, fin) != n_samples) {
    std::fprintf(stderr, "Short read from input\n");
    std::fclose(fin);
    return 1;
  }
  std::fclose(fin);

  FeaturePipeline pipe;
  if (!pipe.begin(cfg)) {
    std::fprintf(stderr, "FeaturePipeline::begin failed\n");
    return 1;
  }

  int out_dim = pipe.outSize();
  size_t chunk_len = (clip_samples > 0) ? clip_samples : n_samples;
  size_t n_clips = (chunk_len > 0) ? (n_samples / chunk_len) : 0;
  size_t frames_per_clip = (chunk_len < (size_t)cfg.win) ? 0 : 1 + (chunk_len - (size_t)cfg.win) / (size_t)cfg.hop;
  size_t n_frames = n_clips * frames_per_clip;
  std::vector<float> out_buf(n_frames * (size_t)out_dim);

  // Warm up cache once if frames exist
  if (n_frames > 0) {
    pipe.compute(samples.data(), out_buf.data());
  }

  double total_us = 0.0;
  double max_us = 0.0;
  for (int r = 0; r < repeats; r++) {
    for (size_t c = 0; c < n_clips; c++) {
      const float *clip_ptr = samples.data() + c * chunk_len;
      for (size_t k = 0; k < frames_per_clip; k++) {
        const float *frame_ptr = clip_ptr + k * (size_t)cfg.hop;
        float *dst_ptr = out_buf.data() + (c * frames_per_clip + k) * (size_t)out_dim;
        auto t0 = std::chrono::steady_clock::now();
        pipe.compute(frame_ptr, dst_ptr);
        auto t1 = std::chrono::steady_clock::now();
        double us = std::chrono::duration<double, std::micro>(t1 - t0).count();
        total_us += us;
        if (us > max_us) max_us = us;
      }
    }
  }

  std::FILE *fout = std::fopen(out_path.c_str(), "wb");
  if (!fout) {
    std::perror("fopen output");
    return 1;
  }
  if (!out_buf.empty()) {
    std::fwrite(out_buf.data(), sizeof(float), out_buf.size(), fout);
  }
  std::fclose(fout);

  size_t total_calls = n_frames * (size_t)repeats;
  double avg_us = total_calls ? (total_us / (double)total_calls) : 0.0;
  std::printf(
      "{\"n_samples\": %zu, \"n_frames\": %zu, \"out_dim\": %d, \"repeats\": %d, "
      "\"avg_us\": %.4f, \"max_us\": %.4f, \"total_us\": %.4f}\n",
      n_samples, n_frames, out_dim, repeats, avg_us, max_us, total_us);
  return 0;
}
