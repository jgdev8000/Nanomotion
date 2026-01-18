from labjack import ljm
import time

handle = ljm.openS("T7", "ANY", "ANY")
print("Connected to T7")

# Test DAC0
print("\n--- DAC0 Test ---")
for v in [0.0, 1.0, 2.5, 5.0]:
    ljm.eWriteName(handle, "DAC0", v)
    time.sleep(0.1)
    readback = ljm.eReadName(handle, "DAC0")
    print(f"Set: {v}V  Read: {readback:.3f}V")

# Test FIO0 (Enable)
print("\n--- FIO0 Test (Enable pin) ---")
ljm.eWriteName(handle, "FIO0", 1)
time.sleep(0.1)
val = ljm.eReadName(handle, "FIO0")
print(f"Set HIGH (disabled): read = {val}")

ljm.eWriteName(handle, "FIO0", 0)
time.sleep(0.1)
val = ljm.eReadName(handle, "FIO0")
print(f"Set LOW (enabled): read = {val}")

# Check what's actually connected
print("\n--- Checking AIN0 (if velocity feedback wired) ---")
ain0 = ljm.eReadName(handle, "AIN0")
print(f"AIN0: {ain0:.3f}V")

ljm.close(handle)
print("\nDone")
