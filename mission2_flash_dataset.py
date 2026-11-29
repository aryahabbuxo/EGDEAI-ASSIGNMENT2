import numpy as np
import zlib
from board_link import Board
from team_audio import clip_list, get_clip

TEAM = 5
FS = 16000
PORT = "/dev/ttyACM1"
BAUD = 2000000

clips = clip_list(TEAM)
print("Clips:", len(clips))

parts = []
for clip_id, label in clips:
    x = get_clip(TEAM, clip_id, fs=FS, antialias=True)
    q = np.clip(np.round(x * 32767), -32768, 32767).astype("<i2")
    parts.append(q)

payload = np.concatenate(parts).tobytes()
expected_crc = zlib.crc32(payload)

print("Payload bytes:", len(payload))
print("Expected CRC32:", f"{expected_crc:08x}")

b = Board(PORT, BAUD, timeout=10)

try:
    print("INFO before:", b.info())

    b.free()
    print("Starting 144-clip stream...")
    result = b.stream(
        payload,
        fs=FS,
        fmt="i16",
        feat=False,
        store="psram",
        max_bytes=len(payload),
        speed=1,
        samples_per_packet=320
    )

    print("STREAM result:", result.get("board"))

    print("PSRAM CRC:", b.crc("psram"))

    print("Saving to flash...")
    print("SAVE:", b.save())

    print("FLASH CRC:", b.crc("flash"))
    print("INFO after:", b.info())

finally:
    b.close()
