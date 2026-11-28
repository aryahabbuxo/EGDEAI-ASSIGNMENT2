import numpy as np
from board_link import Board

PORT = "/dev/ttyACM0"
BAUD = 2000000

tests = [
    (16000, "f32", np.zeros(16000, dtype="<f4")),
    (16000, "i16", np.zeros(16000, dtype="<i2")),
    (16000, "i8",  np.zeros(16000, dtype="<i1")),
    (8000,  "i16", np.zeros(8000, dtype="<i2")),
    (8000,  "i8",  np.zeros(8000, dtype="<i1")),
]

b = Board(PORT, baud=BAUD)

try:
    print("Initial board info:", b.info())
    b.set_baud(BAUD)

    for fs, fmt, x in tests:
        payload = x.tobytes()

        print(f"\n{'='*50}")
        print(f"Testing {fs} Hz | {fmt} | {len(payload)} bytes")
        print("="*50)

        r = b.stream(
            payload,
            fs=fs,
            fmt=fmt,
            feat=False,
            store="none",
            speed=1,
            samples_per_packet=320,
        )

        print("Bytes sent:", r["bytes_sent"])
        print("Send time:", r["send_seconds"])
        print("Audio duration:", r["audio_seconds"])
        print("Board:", r["board"])

finally:
    b.close()
