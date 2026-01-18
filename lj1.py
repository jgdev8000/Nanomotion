from labjack import ljm
import time

handle = ljm.openS("T7", "ANY", "ANY")

print("Testing if FIO4 is actually changing state...\n")

for i in range(5):
    print(f"Setting FIO4 = HIGH")
    ljm.eWriteName(handle, "FIO4", 1)
    state = ljm.eReadName(handle, "FIO4")
    print(f"  Read back: {state} (should be 1)")
    time.sleep(1)
    
    print(f"Setting FIO4 = LOW")
    ljm.eWriteName(handle, "FIO4", 0)
    state = ljm.eReadName(handle, "FIO4")
    print(f"  Read back: {state} (should be 0)")
    time.sleep(1)
    print()

ljm.close(handle)
