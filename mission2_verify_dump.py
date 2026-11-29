import numpy as np
import zlib
from board_link import Board
from team_audio import clip_list, get_clip

TEAM = 5
FS = 16000
PORT = "/dev/ttyACM1"
BAUD = 2000000

# Reconstruct the original payload
clips = clip_list(TEAM)
parts = []

for clip_id, label in clips:
    x = get_clip(TEAM, clip_id, fs=FS, antialias=True)
    q = np.clip(np.round(x * 32767), -32768, 32767).astype("<i2")
    parts.append(q)

original = np.concatenate(parts).tobytes()
original_crc = zlib.crc32(original)

print("Original size:", len(original))
print("Original CRC:", f"{original_crc:08x}")

b = Board(PORT, BAUD, timeout=10)

try:
    print("Dumping recording from flash...")
    dumped = b.dump("flash")

    dump_crc = zlib.crc32(dumped)

    print("Dumped size:", len(dumped))
    print("Dump CRC:", f"{dump_crc:08x}")
    print("Byte-for-byte match:", dumped == original)

finally:
    b.close()
