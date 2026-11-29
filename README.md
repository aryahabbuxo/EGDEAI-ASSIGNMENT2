# Module 2: Edge AI — The Doorbell's Ears

**Team 5 — Edgy**
AI255TBD Edge AI · Sensor Data Acquisition on the Board
Target: ESP32-S3 DevKitC-1 (N16R8)

## Project Overview

This project investigates an end-to-end audio acquisition and processing pipeline
for a resource-constrained ESP32-S3. Audio clips are streamed from a laptop to
the board, processed into log-mel features on-device, stored for persistence
testing, and returned for analysis.

The work covers communication throughput, audio quantisation and sampling,
embedded feature computation, packet-loss accounting, dataset labelling, and
laptop-versus-board feature and classifier comparisons across five missions.

The repository contains the experiment code, embedded implementation,
measurements, dataset, tests, and documentation for the completed work.

## Missions

### Mission 1 — Communication and Data Transfer
- Benchmarked communication throughput across USB interfaces and baud rates.
- Tested real-time audio transfer with different sample formats and packet sizes.
- Evaluated the feasibility and performance of returning embedded features.

### Mission 2 — Sampling, Quantisation and Storage
- Investigated sampling and quantisation effects, including aliasing and SQNR.
- Streamed and recorded a full audio dataset on the ESP32-S3.
- Verified flash persistence using CRC checks and byte-for-byte data comparison after a power cycle.

### Mission 3 — Embedded Feature Computation
- Implemented log-mel feature computation on the ESP32-S3.
- Optimised the embedded implementation and compared it against the NumPy reference.
- Evaluated real-time processing performance.

### Mission 4 — Data Loss and Label Alignment
- Investigated packet-loss accounting and frame alignment.
- Evaluated the effect of missing audio packets on generated feature frames and labels.
- Implemented and tested alignment handling.

### Mission 5 — Dataset Shift and Classification
- Evaluated feature consistency between board and laptop.
- Trained and evaluated a nearest-centroid classifier.
- Investigated dataset split consistency and the impact of input representation and quantisation.

## Repository Structure

| Path | Description |
|---|---|
| `experiments/mission1/` | Mission 1 experiment scripts |
| `experiments/mission2/` | Mission 2 experiment scripts |
| `experiments/mission3/` | Mission 3 feature computation experiment |
| `experiments/mission4/` | Mission 4 packet-loss and alignment experiment |
| `experiments/mission5/` | Mission 5 dataset shift experiment |
| `firmware/doorbell_board_starter/` | ESP32-S3 firmware and embedded feature implementation |
| `reference/` | Untouched starter firmware reference files |
| `tools/` | C++ benchmark harness and board simulator |
| `tests/` | Automated mission tests |
| `docs/` | Mission reports, experiment records and documentation (`missions/`, `methodology/`, `submission/`) |
| `data/` | Datasets and audio pool (`speech_pool.npz`, `team05_dataset.npz`) |
| `results/` | Experimental measurements and generated result tables (`mission1/`–`mission5/`) |
| `plots/` | Experimental plots and visualisations (`mission1/`–`mission3/`, `mission5/`) |
| `board_link.py` | Laptop-to-board communication utilities |
| `classifier.py` | Classification implementation |
| `features_np.py` | NumPy feature computation reference |
| `label.py` | Frame labelling and dataset builder |
| `quantise.py` | Audio quantisation utilities |
| `team_audio.py` | Team audio and dataset utilities |
| `settings.py` | Shared team configuration |

## Setup

### Python Environment

Python 3.10+ is recommended.

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Hardware

- Board: ESP32-S3 N16R8
- Arduino IDE with ESP32 board support installed
- Firmware sketch: `firmware/doorbell_board_starter/doorbell_board_starter.ino` (with `features.h` and `partitions.csv`)
- Select the appropriate ESP32-S3 board configuration
- Enable USB CDC On Boot where required by the firmware
- Ensure the correct port is selected before uploading or running board experiments

### Running Tests

Run the automated test suite from the repository root:

```bash
pytest -v
```

## Key Experimental Results

### Mission 1
- USB communication throughput and real-time audio transfer were evaluated across multiple configurations.
- Native USB and USB-UART transfer performance were compared.
- Feature-return bandwidth and processing delays were investigated.

### Mission 2
- Sampling, quantisation, aliasing and SQNR were experimentally evaluated.
- A full 144-second dataset was transferred and stored on the board.
- Flash persistence was verified through CRC and byte-for-byte dump comparisons.

### Mission 3
- The optimised embedded feature extractor achieved real-time performance for the tested audio configuration.
- Embedded feature results were compared against the NumPy reference implementation.

### Mission 4
- Packet-loss handling and label alignment were tested.
- Missing-packet scenarios were evaluated to examine their impact on feature and label alignment.

### Mission 5
- Board and laptop feature outputs were evaluated for numerical consistency.
- A nearest-centroid classification baseline was evaluated across dataset splits.
- Quantisation and sampling-related changes were studied for their impact on classification performance.

Detailed measurements, methods, and analysis are available in the mission-specific records under `docs/`.

## Documentation and Evidence

Mission-specific documentation, experiment records, and analysis are available in `docs/`.

The repository also includes:
- CSV files containing measured results.
- Plots generated during experimental analysis.
- Automated tests for the implemented pipeline and mission-specific functionality.
- Dataset files and supporting metadata.

## Reproducibility

Experimental results are documented alongside the relevant mission records and supporting files wherever available.

Hardware-dependent experiments require the ESP32-S3 board, the appropriate firmware, and a correctly configured serial connection. Some tests use simulations or offline validation and do not require hardware.
