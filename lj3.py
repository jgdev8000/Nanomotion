from labjack import ljm
import time

h = ljm.openS("T7", "ANY", "ANY")

names = ["FIO1", "EIO1", "CIO1", "MIO1"]  # helps catch “wrong terminal” mistakes

for v in [0, 1, 0, 1]:
    print("\nSetting value =", v)
    for n in names:
        try:
            ljm.eWriteName(h, n, v)
            r = ljm.eReadName(h, n)
            print(f"  {n}: readback = {r}")
        except Exception as e:
            print(f"  {n}: {e}")
    time.sleep(1)

ljm.close(h)

