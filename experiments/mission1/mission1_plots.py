import os
import matplotlib.pyplot as plt

_PLOTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "plots", "mission1")
os.makedirs(_PLOTS_DIR, exist_ok=True)

# --------------------------------------------------
# Plot 1: Port throughput vs nominal baud
# --------------------------------------------------
bauds = [115200, 921600, 2000000]

acm0 = [11345, 89886, 189920]
acm1 = [399296, 410000, 396700]

plt.figure(figsize=(8, 5))
plt.plot(bauds, acm0, marker="o", label="ACM0 - USB Serial")
plt.plot(bauds, acm1, marker="o", label="ACM1 - Native USB")
plt.xlabel("Nominal baud rate")
plt.ylabel("Measured throughput (bytes/s)")
plt.title("Port Throughput vs Nominal Baud Rate")
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.savefig(os.path.join(_PLOTS_DIR, "mission1_port_throughput.png"), dpi=300)
plt.close()

# --------------------------------------------------
# Plot 2: Packet size vs throughput
# --------------------------------------------------
packet_sizes = [8, 64, 320, 1024]
throughput = [87445, 278211, 441443, 540923]

plt.figure(figsize=(8, 5))
plt.plot(packet_sizes, throughput, marker="o")
plt.xlabel("Samples per packet")
plt.ylabel("Measured throughput (bytes/s)")
plt.title("Packet Size vs Maximum Throughput")
plt.grid(True)
plt.tight_layout()
plt.savefig(os.path.join(_PLOTS_DIR, "mission1_packet_throughput.png"), dpi=300)
plt.close()

# --------------------------------------------------
# Plot 3: Raw audio bandwidth by configuration
# --------------------------------------------------
configs = [
    "16kHz f32",
    "16kHz i16",
    "16kHz i8",
    "8kHz i16",
    "8kHz i8",
]

bandwidth = [64000, 32000, 16000, 16000, 8000]

plt.figure(figsize=(8, 5))
plt.bar(configs, bandwidth)
plt.ylabel("Raw bandwidth (bytes/s)")
plt.title("Audio Configuration vs Raw Data Bandwidth")
plt.xticks(rotation=20)
plt.grid(axis="y")
plt.tight_layout()
plt.savefig(os.path.join(_PLOTS_DIR, "mission1_audio_bandwidth.png"), dpi=300)
plt.close()

print("Plots saved:")
print(os.path.join(_PLOTS_DIR, "mission1_port_throughput.png"))
print(os.path.join(_PLOTS_DIR, "mission1_packet_throughput.png"))
print(os.path.join(_PLOTS_DIR, "mission1_audio_bandwidth.png"))
