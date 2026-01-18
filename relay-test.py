from labjack import ljm
import time

handle = ljm.openS("T7", "ANY", "ANY")

print("Testing SRD-05VDC-SL-C relay...\n")

# Method 1: Just write directly (no direction setting needed)
print("FIO4 = HIGH (relay should turn OFF)")
ljm.eWriteName(handle, "FIO4", 1)
time.sleep(1)
print("  Relay module LED: ON or OFF?")
print("  Did you hear a click?")
input("Press Enter...\n")

print("FIO4 = LOW (relay should turn ON)")
ljm.eWriteName(handle, "FIO4", 0)
time.sleep(1)
print("  Relay module LED: ON or OFF?")
print("  Did you hear a click?")
input("Press Enter...\n")

print("Toggling 5 times...")
for i in range(5):
    ljm.eWriteName(handle, "FIO4", 1)
    print("HIGH", end=" ")
    time.sleep(0.5)
    ljm.eWriteName(handle, "FIO4", 0)
    print("LOW", end=" ")
    time.sleep(0.5)

print("\n\nDone!")
ljm.close(handle)
