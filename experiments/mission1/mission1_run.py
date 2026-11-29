import numpy as np
from board_link import Board

PORT = "/dev/ttyACM0"
INITIAL_BAUD = 2000000
TEST_BAUD = 2000000

x = np.zeros(16000, dtype="<i2")
payload = x.tobytes()

b = Board(PORT, baud=INITIAL_BAUD)

try:
    print("Initial board info:", b.info())

    b.set_baud(TEST_BAUD)

    print(f"\nPort: {PORT}")
    print(f"Baud: {TEST_BAUD}")

    r = b.stream(
        payload,
        fs=16000,
        fmt="i16",
        feat=False,
        store="none",
        speed=0,
        samples_per_packet=1024,
    )

    print("\n--- RESULTS ---")
    print("Bytes sent:", r["bytes_sent"])
    print("Send time:", r["send_seconds"])
    print("Audio duration:", r["audio_seconds"])
    print("Board:", r["board"])

finally:
    b.close()