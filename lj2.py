from labjack import ljm
import time

handle = ljm.openS("T7", "ANY", "ANY")

print("Testing FIO1 (with nothing connected)...\n")

print("FIO1 = HIGH")
ljm.eWriteName(handle, "FIO1", 1)
print("Measure at LabJack FIO1 terminal")
input("Voltage: ___ V\nPress Enter...\n")

print("FIO1 = LOW")
ljm.eWriteName(handle, "FIO1", 0)
print("Measure at LabJack FIO1 terminal")
input("Voltage: ___ V\nPress Enter...")

ljm.close(handle)
