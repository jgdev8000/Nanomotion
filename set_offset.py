#!/usr/bin/env python3
"""
AB5 Set_Offset Procedure (Correct Sequence)

1. Find standstill voltage by hunting
2. Disable -> Enable toggle while holding that voltage
3. Short Pin 19 to GND for ~1 second, then release

Press Ctrl+C anytime to abort safely.
"""
from labjack import ljm
import time
import sys

RELAY_ON = 1
RELAY_OFF = 0

handle = None
current_voltage = 0.0

def safe_shutdown():
    global handle
    if handle:
        try:
            ljm.eWriteName(handle, "DAC0", 0.0)
            ljm.eWriteName(handle, "FIO4", RELAY_OFF)
            print("\n** Motor disabled, DAC0=0V **")
        except:
            pass
        try:
            ljm.close(handle)
        except:
            pass

def set_dac(v):
    global current_voltage
    v = max(0.0, min(5.0, v))
    current_voltage = v
    ljm.eWriteName(handle, "DAC0", v)

try:
    print("=" * 50)
    print("AB5 SET_OFFSET PROCEDURE")
    print("=" * 50)

    handle = ljm.openS("T7", "ANY", "ANY")
    print(f"Connected to LabJack T7\n")

    # Step 1: Enable and hunt for standstill
    print("STEP 1: Find standstill voltage")
    print("-" * 50)

    set_dac(0.0)
    ljm.eWriteName(handle, "FIO4", RELAY_ON)
    print("Motor ENABLED at 0.000 V")
    print("\nCommands:")
    print("  u = increase voltage (+5mV)")
    print("  d = decrease voltage (-5mV)")
    print("  U = increase voltage (+25mV)")
    print("  D = decrease voltage (-25mV)")
    print("  s = STANDSTILL FOUND - proceed to Step 2")
    print("  q = quit\n")

    while True:
        cmd = input(f"DAC0 = {current_voltage:.3f} V > ").strip().lower()

        if cmd == 'u':
            set_dac(current_voltage + 0.005)
        elif cmd == 'd':
            set_dac(current_voltage - 0.005)
        elif cmd == 'U':
            set_dac(current_voltage + 0.025)
        elif cmd == 'D':
            set_dac(current_voltage - 0.025)
        elif cmd == 's':
            break
        elif cmd == 'q':
            print("Aborted.")
            safe_shutdown()
            sys.exit(0)
        else:
            print("  (u/d/U/D/s/q)")

    standstill_v = current_voltage
    print(f"\nStandstill found at {standstill_v:.3f} V")

    # Step 2: Disable -> Enable toggle
    print("\nSTEP 2: Toggle Enable OFF -> ON")
    print("-" * 50)
    input("Press Enter to toggle enable (keep DAC0 steady)...")

    print("Disabling...")
    ljm.eWriteName(handle, "FIO4", RELAY_OFF)
    time.sleep(0.3)

    print("Enabling...")
    ljm.eWriteName(handle, "FIO4", RELAY_ON)
    time.sleep(0.2)

    # Step 3: Short Pin 19
    print("\nSTEP 3: Short Pin 19 to GND")
    print("-" * 50)
    print(">>> SHORT PIN 19 TO GND NOW FOR ~1 SECOND <<<")
    print(">>> THEN RELEASE <<<")
    input("\nPress Enter AFTER you have shorted and released Pin 19...")

    print("\nSet_Offset complete!")
    print(f"Zero point should now be {standstill_v:.3f} V")

    # Step 4: Verify
    print("\nSTEP 4: Verify calibration")
    print("-" * 50)
    input("Press Enter to test - motor should stay still at 0V...")

    set_dac(0.0)
    print("DAC0 = 0.000 V - motor should be STILL")
    time.sleep(3)

    response = input("\nIs motor still? (y/n): ").strip().lower()

    if response == 'y':
        print("\nCALIBRATION SUCCESSFUL!")
        print(f"Zero offset was {standstill_v:.3f} V")
    else:
        print("\nCalibration may need retry.")
        print("Make sure to short Pin 19 AFTER the enable toggle.")

except KeyboardInterrupt:
    print("\n\n** ABORTED **")

finally:
    safe_shutdown()
