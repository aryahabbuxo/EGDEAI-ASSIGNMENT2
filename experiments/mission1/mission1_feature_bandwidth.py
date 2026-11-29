import numpy as np
from board_link import Board

PORT = "/dev/ttyACM0"
BAUD = 2000000

x = np.zeros(16000, dtype="<i2")
payload = x.tobytes()

b = Board(PORT, baud=BAUD)

try:
    print("Board info:", b.info())
    b.set_baud(BAUD)

    r = b.stream(
        payload,
        fs=16000,
        fmt="i16",
        feat=True,
        store="none",
        speed=1,
        samples_per_packet=320,
    )

    print("\n--- FEATURE RESULTS ---")
    for key, value in r.items():
        if key == "features":
            print("Features shape:", np.shape(value))
            print("Features dtype:", np.asarray(value).dtype)
            print("Features array:", value)
        else:
            print(key, ":", value)

finally:
    b.close()
